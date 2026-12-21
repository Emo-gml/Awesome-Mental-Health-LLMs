"""Publish new library discoveries without reclassifying them as curated papers."""

import html
import re
from datetime import date
from urllib.parse import quote, unquote, urlsplit

from library import ROOT, canonical, key, parse_readme, read

START = "<!-- mindlit:papers -->"
END = "<!-- /mindlit:papers -->"
SOURCES = {"arXiv": {"arxiv.org"}, "PubMed": {"doi.org", "pubmed.ncbi.nlm.nih.gov"}}
VERSION = re.compile(
    r"<details(?: open)?>\n<summary><strong>(?:🆕 )?Update v(\d+)\.(\d+) · "
)
TOPICS = {
    "心理咨询": "Counseling",
    "情感支持": "Emotional Support",
    "评测与基准": "Evaluation",
    "抑郁与焦虑": "Depression & Anxiety",
    "风险识别": "Risk Detection",
    "安全与伦理": "Safety & Ethics",
    "多模态": "Multimodal LLMs",
    "智能体": "Agents",
    "认知行为疗法": "CBT",
    "患者模拟": "Patient Simulation",
    "临床评估": "Clinical Assessment",
    "长期交互": "Longitudinal Interaction",
    "模型训练": "Model Training",
    "综述": "Review",
    "数据集": "Datasets",
    "推理策略": "Reasoning",
    "心理健康": "Mental Health",
}


def entry(p, labels):
    venue = safe_title(p.get("venue") or p["source"])
    tags = " · ".join(f"`{label}`" for label in labels)
    href = quote(p["url"], safe=":/%.-_")
    return (
        f"- **{safe_title(p['title'])}**<br>\n"
        f"  *{venue} {p['date'][:4]}* · {tags}<br>\n"
        f"  [📄 Paper]({href})"
    )


def identifier(url):
    url = canonical(unquote(url.strip()))
    doi = re.search(r"\b10\.\d{4,9}/\S+", url)
    return (doi[0] if doi else url).casefold()


def safe_title(title):
    # Only the generated link may contain Markdown or HTML syntax.
    return re.sub(
        r"[|*_`\[\]\\~@]",
        lambda m: f"&#{ord(m[0])};",
        html.escape(" ".join(title.split()), quote=False),
    )


def missing(text, papers):
    listed = list(parse_readme(text))
    titles = {key(html.unescape(p["title"])) for p in listed}
    urls = {identifier(p["url"]) for p in listed}
    rows = []
    for p in sorted(papers, key=lambda p: p["date"], reverse=True):
        source = p["source"]
        if source not in SOURCES:
            continue
        title, url = key(p["title"]), identifier(p["url"])
        if not title or title in titles or url in urls:
            continue
        parts = urlsplit(p["url"])
        if (
            parts.scheme != "https"
            or parts.netloc not in SOURCES[source]
            or not re.fullmatch(r"\d{4}(?:-\d{2}){0,2}", p["date"])
        ):
            raise ValueError("Invalid discovery metadata")
        rows.append(p)
        titles.add(title)
        urls.add(url)
    return rows


def render(text, papers, today):
    if text.count(START) != text.count(END):
        raise ValueError("Unbalanced generated paper markers")
    rows = missing(text, papers)
    if not rows:
        return text
    first = VERSION.search(text)
    if not first:
        raise ValueError("Could not locate the latest Updates entry")
    major, minor = map(int, first.groups())
    entries = []
    subjects = []
    for paper in rows:
        labels = [TOPICS[t] for t in paper.get("tags", []) if t in TOPICS][:2]
        labels = labels or ["Mental Health"]
        subjects.extend(labels)
        entries.append(entry(paper, labels))
    count = len(entries)
    label = f"{count} paper" + ("s" if count != 1 else "")
    summary = ", ".join(list(dict.fromkeys(subjects))[:3])
    content = "\n\n".join([START, *entries, END])
    block = (
        f"<details open>\n<summary><strong>🆕 Update v{major}.{minor + 1} · {label}</strong>"
        f" — {html.escape(summary)} · {today}</summary>\n\n{content}\n\n</details>\n\n"
    )
    previous = first[0].replace("<details open>", "<details>").replace("🆕 ", "")
    return text[: first.start()] + block + previous + text[first.end() :]


if __name__ == "__main__":
    path = ROOT.parent / "README.md"
    text = path.read_text(encoding="utf8")
    papers = read("src/library.json")["papers"]
    result = render(text, papers, date.today())
    if result != text:
        if missing(result, papers):
            raise ValueError("Could not round-trip generated rows")
        path.write_text(result, encoding="utf8")
        print("Added", result.count("Paper](") - text.count("Paper]("), "papers")
    else:
        print("No new papers")
