"""Public scholarly APIs. Successful batches are persisted in gh-pages/feed.json."""

import html
import json
import re
import time
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from urllib.parse import urlencode
from urllib.request import Request, urlopen

MIND = r"\b(?:mental (?:health|illness|disorder\w*|distress|well-?being)|psychotherap\w*|psychiatr\w*|counsel[l]?ing|depression|depressive|anxiety|suicid\w*|self[- ]harm|emotional support|suicidality|panic attack|therapists?|mental disorders?|psychologists?|psychological (?:support|distress|counsel\w*)|cognitive behavio[u]?ral therapy|schizophren\w*|PTSD)\b"
MODEL = r"\b(?:large language models?|LLMs?|ChatGPT|GPT[- ]?[345][\w.]*|generative AI|foundation models?|multimodal language models?)\b"


def relevant(title, abstract):
    text = title + " " + abstract
    return bool(
        re.search(MIND, text, re.IGNORECASE)
        and re.search(MODEL, text, re.IGNORECASE)
        and (
            re.search(MIND, title, re.IGNORECASE)
            or (
                re.search(MODEL, title, re.IGNORECASE)
                and len(re.findall(MIND, abstract, re.IGNORECASE)) >= 3
            )
        )
        and not re.search(
            r"(?:writing|displacement|erosion|academic|learning)[- ]anxiety",
            title,
            re.IGNORECASE,
        )
    )


def get(base, params):
    url = base + "?" + urlencode(params)
    req = Request(
        url,
        headers={
            "User-Agent": "MindLit/1.0 (https://github.com/Emo-gml/Awesome-Mental-Health-LLMs)"
        },
    )
    for attempt in range(3):
        try:
            with urlopen(req, timeout=35) as res:
                return res.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))


def clean(s):
    return " ".join(html.unescape(re.sub("<[^>]+>", " ", s or "")).split())


def europepmc(start, today):
    topics = [
        "mental health",
        "psychotherapy",
        "psychiatry",
        "depression",
        "anxiety",
        "suicide",
        "psychological counseling",
        "cognitive behavioral therapy",
        "emotional support",
    ]
    models = [
        "large language model",
        "large language models",
        "LLM",
        "LLMs",
        "ChatGPT",
        "generative AI",
    ]

    def clause(words):
        return "(" + " OR ".join(f'TITLE_ABS:"{w}"' for w in words) + ")"

    query = f"{clause(topics)} AND {clause(models)} AND SRC:MED AND CREATION_DATE:[{start} TO {today}]"
    cursor = "*"
    while cursor:
        data = json.loads(
            get(
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                dict(
                    query=query,
                    format="json",
                    resultType="core",
                    pageSize=100,
                    cursorMark=cursor,
                ),
            )
        )
        rows = data["resultList"]["result"]
        for item in rows:
            title = clean(item["title"]).rstrip(".")
            abstract = clean(item.get("abstractText"))
            published = item.get("firstPublicationDate") or str(item.get("pubYear", ""))
            if not published or published > str(today) or not relevant(title, abstract):
                continue
            doi = item.get("doi", "")
            yield dict(
                title=title,
                date=published,
                authors=[
                    a["fullName"]
                    for a in item.get("authorList", {}).get("author", [])
                    if a.get("fullName")
                ],
                venue=item.get("journalInfo", {})
                .get("journal", {})
                .get("medlineAbbreviation")
                or "PubMed",
                abstract=abstract,
                url="https://doi.org/" + doi
                if doi
                else "https://pubmed.ncbi.nlm.nih.gov/" + item["id"],
                source="PubMed",
            )
        next_cursor = data.get("nextCursorMark")
        if not rows or next_cursor == cursor or len(rows) < 100:
            break
        cursor = next_cursor
        time.sleep(1)


def arxiv(start, today):
    terms = [
        "mental health",
        "psychotherapy",
        "psychiatry",
        "psychological counseling",
        "emotional support",
        "suicide",
        "depression detection",
        "depression assessment",
    ]
    query = (
        "("
        + " OR ".join(f'all:"{term}"' for term in terms)
        + ') AND (all:"large language model" OR all:LLM OR all:LLMs OR all:ChatGPT)'
    )
    query += f" AND submittedDate:[{start:%Y%m%d}0000 TO {today:%Y%m%d}2359]"
    offset = 0
    while True:
        feed = ET.fromstring(
            get(
                "https://export.arxiv.org/api/query",
                dict(
                    search_query=query,
                    start=offset,
                    max_results=100,
                    sortBy="submittedDate",
                    sortOrder="descending",
                ),
            )
        )
        entries = feed.findall("{*}entry")
        for entry in entries:
            title = " ".join(entry.findtext("{*}title").split())
            abstract = " ".join(entry.findtext("{*}summary").split())
            if title == "Error":
                raise ValueError(abstract)
            if relevant(title, abstract):
                yield dict(
                    title=title,
                    abstract=abstract,
                    date=entry.findtext("{*}published")[:10],
                    venue="arXiv",
                    source="arXiv",
                    url=entry.findtext("{*}id").replace("http:", "https:"),
                    authors=[a.text for a in entry.findall("{*}author/{*}name")],
                )
        offset += len(entries)
        if len(entries) < 100 or offset >= int(feed.findtext("{*}totalResults")):
            break
        time.sleep(4)


def update(cache, today):
    dates = cache.setdefault("sync", {})
    records = cache.setdefault("papers", {})
    ok = False
    for source, fetch in [("PubMed", europepmc), ("arXiv", arxiv)]:
        start = (
            date.fromisoformat(dates[source]) - timedelta(days=7)
            if source in dates
            else today - timedelta(days=30)
        )
        try:
            batch = list(fetch(start, today))
        except (
            OSError,
            ET.ParseError,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
        ) as exc:
            print(
                f"::warning::{source} unavailable, kept previous records. {exc}",
                flush=True,
            )
            continue
        for row in batch:
            url = re.sub(r"v\d+$", "", row["url"]) if source == "arXiv" else row["url"]
            records[url] = dict(row, url=url)
        dates[source] = str(today)
        ok = True
        print(f"{source}: {len(batch)} matches since {start}", flush=True)
    if not ok:
        raise RuntimeError("All sources failed. Previous publication preserved.")
