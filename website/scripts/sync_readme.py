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
ROW = re.compile(r"^\| [0-9-]+ \| ([^|]+) \| \[(arXiv|PubMed)\]\(([^)]+)\) \|$", re.M)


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
    manual = list(parse_readme(text))
    titles = {key(p["title"]) for p in manual}
    urls = {identifier(p["url"]) for p in manual}
    for title, _, url in ROW.findall(text):
        titles.add(key(html.unescape(title)))
        urls.add(identifier(url))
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
        href = quote(p["url"], safe=":/%.-_")
        rows.append(f"| {p['date']} | {safe_title(p['title'])} | [{source}]({href}) |")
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
    version = tuple(map(int, first.groups()))
    count = len(rows)
    label = f"{count} paper" + ("s" if count != 1 else "")
    table = "\n".join(
        [
            START,
            "",
            f"Automatically discovered on {today} · Not manually reviewed.",
            "",
            "| Published | Title | Link |",
            "| --- | --- | --- |",
            *rows,
            "",
            END,
        ]
    )
    # Backfill v1.11 only once. Keep its hand-written entry and code link intact.
    if version == (1, 11) and START not in text:
        stop = text.index("</details>", first.end())
        current = text[first.start() : stop]
        old = "Update v1.11 · 1 paper</strong> — Multi-Session Counseling"
        if old not in current or "Lyncia-o1:" not in current:
            raise ValueError("Unexpected manual v1.11 entry")
        current = current.replace(
            old,
            f"Update v1.11 · {count + 1} papers</strong> — Multi-Session Counseling &amp; Mental Health LLMs",
        )
        supplement = (
            f"<details>\n<summary>Automatic discoveries · {label} · arXiv &amp; PubMed</summary>\n\n"
            f"{table}\n\n</details>\n\n"
        )
        return text[: first.start()] + current + supplement + text[stop:]
    major, minor = version
    block = (
        f"<details open>\n<summary><strong>🆕 Update v{major}.{minor + 1} · {label}</strong>"
        f" — {today} · Automatic discoveries</summary>\n\n{table}\n\n</details>\n\n"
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
        print("Added", len(ROW.findall(result)) - len(ROW.findall(text)), "papers")
    else:
        print("No new papers")
