"""Build a searchable, offline index from the survey and incremental API results."""

import argparse
import json
import re
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from urllib.parse import quote

from feeds import relevant, update

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r"\[([^\[\]]+)\]\(\s*(https?://[^)\s]+)\s*\)")
TOPICS = {
    "心理咨询": r"counsel|psychotherap|therapis|therapeutic|therapy|help.seeking|psychological support",
    "情感支持": r"empath|compassion|emotional support|emotion regulation|emotional intelligence|supportive dialogue",
    "评测与基准": r"bench|evaluat|rubric|competenc|assessing (?:the )?(?:ability|quality|large)",
    "抑郁与焦虑": r"depress|anxiety|anxious|panic",
    "风险识别": r"suicid|self.harm|crisis|risk (?:assess|detect|predict)|early (?:warning|detection)",
    "安全与伦理": r"ethic|safe|bias|fairness|adversarial|manipulat|privacy|harmful|responsible|trust|sycophan",
    "多模态": r"multi.modal|multimodal|speech|audio|acoustic|sensor|wearable|facial|visual|video|voice|gaze",
    "智能体": r"agent|chatbot|companion",
    "认知行为疗法": r"\bcbt\b|cognitive.beha|cognitive distort",
    "患者模拟": r"(?:client|patient|seeker|user) simulat|simulat\w* (?:client|patient|seeker)|role.play",
    "临床评估": r"psychiatr|diagnos|clinical reasoning|mental (?:illness|disorder)|screening|schizophren|PTSD",
    "长期交互": r"multi.session counsel|longitudinal counsel",
    "模型训练": r"fine.tun|adaptation|reinforcement|instruction.tun|alignment|distillat|training|tuning",
    "综述": r"survey|systematic review|scoping review|meta.analysis|literature review",
    "数据集": r"dataset|corpus|corpora",
}
SECTIONS = {
    "1.1": "模型训练",
    "1.2": "推理策略",
    "1.3": "多模态",
    "2.1": "长期交互",
    "2.2": "心理咨询",
    "2.3": "智能体",
    "2.4": "安全与伦理",
    "4": "评测与基准",
}


def key(title):
    return re.sub(r"[\W_]+", "", title.casefold())


def canonical(url):
    arxiv = re.search(r"arxiv.org/(?:abs|pdf|html)/(\d{4}\.\d+)", url)
    if arxiv:
        return "https://arxiv.org/abs/" + arxiv[1]
    if "aclanthology.org/" in url:
        return url.rstrip("/").removesuffix(".pdf")
    return url.rstrip("/")


def parse_readme(text):
    section = ""
    # Keep multiline entries intact, including a Paper link on a separate line.
    for block in re.split(r"\n(?=##|\||- )", text):
        heading = re.match(r"#{2,3} (\d+(?:\.\d+)?)", block)
        if heading:
            section = heading[1]
        links = [(label.split(" ", 1)[-1], link) for label, link in LINK.findall(block)]
        url = next((link for label, link in links if label == "Paper"), "")
        if not url:
            continue
        tags, resources, hints = [], [], []
        dataset_date = ""
        if block.startswith("- **"):
            title = block.split("**")[1].strip()
            venue, year = re.search(r"\n\s*\*([^*]+?) (20\d\d)\*", block).groups()
            hints = re.findall(r"`([^`\n]+)`", block)
        else:
            if block.startswith("|"):
                _, name, rawdate, desc, *_ = [c.strip(" *") for c in block.split("|")]
                resources.append({"name": name, "desc": desc})
                tags.append("数据集")
                if re.fullmatch(r"20\d\d\.\d{1,2}", rawdate):
                    y, m = rawdate.split(".")
                    dataset_date = y + "-" + m.zfill(2)
            elif section in SECTIONS:
                tags.append(SECTIONS[section])
            match = re.search(r"\(\*([^*]+)\*\)\s*(.*?)\s*\[\[", block, re.DOTALL)
            venuepart, title = match.groups()
            venue = re.split("['’]", venuepart)[0]
            yr = re.search("['’](1[0-9]|2[0-9])$", venuepart)
            year = "20" + yr[1] if yr else ""
            if not year and "aclanthology.org/20" in url:
                year = url.split("org/")[1][:4]
        url = canonical(url)
        if venue.lower() == "arxiv":
            venue = "arXiv"
            code = re.search(r"arxiv.org/abs/(\d\d)(\d\d)", url)
            if code:
                year = f"20{code[1]}-{code[2]}"
        yield dict(
            title=" ".join(title.strip(" *").split()),
            venue=venue.rstrip(","),
            date=year or dataset_date[:4],
            url=url,
            links=[dict(name=n, url=u) for n, u in links if n != "Paper"],
            tags=tags,
            hints=hints,
            resources=resources,
            source="README",
        )


def combine(rows, metadata):
    by_title = {}
    verified = {key(m["title"]): url for url, m in metadata.items()}
    urls = Counter(r["url"] for r in rows)
    for p in rows:
        k = key(p["title"])
        if (
            p["source"] == "README"
            and k in verified
            and p["url"] in metadata
            and key(metadata[p["url"]]["title"]) != k
        ):
            p["url"] = verified[k]
        meta = metadata.get(p["url"])
        if meta:
            match = SequenceMatcher(None, k, key(meta["title"])).ratio()
            if match >= 0.80:
                p.update(authors=meta["authors"], abstract=meta["abstract"])
                if p["venue"] == "arXiv" or "aclanthology.org/" in p["url"]:
                    p["date"] = meta["date"]
            else:
                p["review"] = True
        elif (
            urls[p["url"]] > 1
            and len({key(r["title"]) for r in rows if r["url"] == p["url"]}) > 1
        ):
            p["review"] = True
        if p.get("review"):
            p["url"] = "https://scholar.google.com/scholar?q=" + quote(p["title"])
            if p["venue"] == "arXiv":
                p["date"] = p["date"][:4]
        if k in by_title:
            existing = by_title[k]
            for field in ("resources", "links", "tags", "hints"):
                for value in p.get(field, []):
                    if value not in existing[field]:
                        existing[field].append(value)
            if existing.get("review") and not p.get("review"):
                for field in ("url", "date", "venue"):
                    existing[field] = p[field]
                existing.pop("review")
            for field in ("authors", "abstract", "date"):
                if not existing.get(field) and p.get(field):
                    existing[field] = p[field]
            continue
        for field in ("resources", "links", "tags", "hints", "authors"):
            p.setdefault(field, [])
        by_title[k] = p
    for p in by_title.values():
        terms = " ".join(
            [p["title"], *p["hints"], *(r["desc"] for r in p["resources"])]
        )
        extra = [
            tag
            for tag, regex in TOPICS.items()
            if re.search(regex, terms, re.IGNORECASE)
        ]
        if not extra and not p["tags"]:
            extra = [
                tag
                for tag, regex in TOPICS.items()
                if re.search(regex, p.get("abstract", ""), re.IGNORECASE)
            ][:2]
        p["tags"] = list(dict.fromkeys(p["tags"] + extra)) or ["心理健康"]
    return list(by_title.values())


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def write(name, data):
    (ROOT / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8"
    )


def curated_text(text):
    # The same papers appear in Updates and feed.json. Keep the feed's authors,
    # dates, abstracts and source when building the searchable index.
    return re.sub(
        r"<!-- mindlit:papers -->.*?<!-- /mindlit:papers -->", "", text, flags=re.DOTALL
    )


def main(refresh):
    feed = (
        read("feed.json") if (ROOT / "feed.json").exists() else read("data/seed.json")
    )
    if refresh:
        update(feed, date.today())
        write("feed.json", feed)
    text = (ROOT.parent / "README.md").read_text(encoding="utf8")
    manual = curated_text(text)
    rows = list(parse_readme(manual))
    if len(rows) != manual.count("Paper](") or not rows:
        raise ValueError("Check README formatting: not all Paper links parsed")
    # The approved record preserves original spelling and author details.
    if (ROOT / "data/approved.json").exists():
        approved = {p["url"]: p for p in read("data/approved.json").values()}
        for row in rows:
            if row["url"] in approved:
                p = approved[row["url"]]
                row.update(
                    title=p["title"],
                    venue=p["venue"],
                    authors=p["authors"],
                    tags=list(p["tags"]),
                )
    print(f"Imported {len(rows)} README references")
    rows.extend(
        r
        for r in feed["papers"].values()
        if relevant(r["title"], r.get("abstract", ""))
    )
    papers = combine(
        rows, {**read("data/arxiv.json"), **read("data/aclanthology.json")}
    )
    print(len(papers), "unique papers", Counter(p["source"] for p in papers))
    survey = re.search(r"@article\{hu2026pattern,.*?\n\}", text, re.DOTALL)
    if not survey:
        raise ValueError("Missing survey BibTeX entry in the root README")
    write(
        "src/library.json",
        dict(papers=papers, sync=feed["sync"], surveyBib=survey[0]),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true")
    main(parser.parse_args().update)
