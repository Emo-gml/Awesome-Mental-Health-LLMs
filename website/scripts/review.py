"""GitHub Issues review workflow. Never fetch a URL supplied by a contributor."""

import html
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from library import ROOT, canonical, key, parse_readme, read, write
from sync_readme import TOPICS, VERSION, entry, identifier

APPROVE = "paper-approved"
PENDING = "paper-pending"
ADDED = "paper-added"
INVALID = "paper-invalid"
DUPLICATE = "paper-duplicate"
LABELS = {
    PENDING: ("e7f5ff", "Paper submission awaiting review"),
    APPROVE: (
        "21876a",
        "Check to approve and publish this paper (write access required)",
    ),
    ADDED: ("85e0bb", "Paper published in MindLit"),
    INVALID: (
        "ffcc8a",
        "Check submission fields or recent edits, then reapply paper-approved",
    ),
    DUPLICATE: ("d6ceff", "Paper is already in the library"),
}
# Values match the English topic labels on the bilingual form.
TOPIC_IDS = {label.casefold(): tag for tag, label in TOPICS.items()}
TOPIC_IDS.update(
    {
        "benchmarks": "评测与基准",
        "multimodal": "多模态",
        "long-term interaction": "长期交互",
        "surveys": "综述",
    }
)
FIELDS = {
    "Title": 300,
    "Year": 4,
    "URL": 450,
    "Venue": 100,
    "Topic": 60,
    "Code": 260,
    "Authors": 350,
    "Relevance": 240,
}
STORE = "data/approved.json"


def link(value):
    u = urlsplit(value)
    if (
        u.scheme != "https"
        or not re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", u.netloc)
        or u.path in ("", "/")
        or re.search(r'[\s<>\\"]', value)
    ):
        raise ValueError("Invalid public HTTPS link")
    return quote(value, safe=":/%.-_?&=+#,;~")


def parse(body):
    if not body or len(body) > 2600:
        raise ValueError("Invalid issue length")
    lines = body.strip().splitlines()
    if not lines or lines[0].strip() != "### MindLit paper":
        raise ValueError("Invalid submission header")
    values = {}
    for line in lines[1:]:
        if not line.strip():
            continue
        k, sep, v = line.partition(":")
        v = v.strip()
        if (
            not sep
            or k not in FIELDS
            or k in values
            or len(v) > FIELDS[k]
            or re.search(r"</?script\b|<!--", v, re.IGNORECASE)
            or re.search(r"[\x00-\x1f\u202a-\u202e\u2066-\u2069]", v)
        ):
            raise ValueError("Invalid or repeated field")
        values[k] = v
    if any(not values.get(k) for k in ("Title", "URL", "Year", "Venue", "Topic")):
        raise ValueError("Missing fields")
    topic = TOPIC_IDS.get(values["Topic"].casefold())
    year = values["Year"]
    if (
        not topic
        or not key(values["Title"])
        or not re.fullmatch(r"20[0-9]{2}", year)
        or int(year) > date.today().year
    ):
        raise ValueError("Invalid paper details")
    url = canonical(link(values["URL"]))
    code = link(values["Code"]) if values.get("Code") else ""
    authors = [
        s.strip() for s in re.split("[;；]", values.get("Authors", "")) if s.strip()
    ]
    return dict(
        title=values["Title"],
        date=year,
        url=url,
        venue=values["Venue"],
        authors=authors,
        tags=[topic],
        code=code,
    )


def incorporate(text, store, feed, issue, today):
    number = str(issue["number"])
    if number in store:
        return ADDED, text
    paper = parse(issue["body"])
    ref = identifier(paper["url"])
    title = key(paper["title"])
    listed = [*parse_readme(text), *feed]
    if any(
        identifier(p["url"]) == ref or key(html.unescape(p["title"])) == title
        for p in listed
    ):
        return DUPLICATE, text
    first = VERSION.search(text)
    if not first:
        raise RuntimeError("Missing README version")
    major, minor = map(int, first.groups())
    label = TOPICS[paper["tags"][0]]
    item = entry(paper, [label])
    if paper["code"]:
        item += " · [💻 Code](" + paper["code"] + ")"
    section = (
        f"<details open>\n<summary><strong>🆕 Update v{major}.{minor + 1} · 1 paper</strong>"
        f" — {html.escape(label)} · {today}</summary>\n\n{item}\n\n</details>\n\n"
    )
    previous = first[0].replace("<details open>", "<details>").replace("🆕 ", "")
    revised = text[: first.start()] + section + previous + text[first.end() :]
    if len(list(parse_readme(revised))) != len(list(parse_readme(text))) + 1:
        raise ValueError("Could not import this paper")
    store[number] = paper
    return ADDED, revised


def api(path, method="GET", data=None):
    base = "https://api.github.com/repos/" + os.environ["GITHUB_REPOSITORY"]
    req = Request(
        base + path,
        method=method,
        headers={
            "Authorization": "Bearer " + os.environ["GH_TOKEN"],
            "User-Agent": "MindLit-review",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
        },
        data=json.dumps(data).encode() if data is not None else None,
    )
    with urlopen(req, timeout=20) as response:
        raw = response.read()
        return json.loads(raw) if raw else None


def setup():
    existing = {label["name"] for label in api("/labels?per_page=100")}
    for name, (color, desc) in LABELS.items():
        if name not in existing:
            api("/labels", "POST", dict(name=name, color=color, description=desc))


def labels(issue):
    return {l["name"] for l in issue["labels"]}


def mark(number, status):
    path = f"/issues/{number}"
    current = api(path)
    existing = labels(current)
    desired = {status}
    if status == INVALID:
        desired.add(PENDING)
    if status == ADDED:
        desired.add(APPROVE)
    api(path + "/labels", "POST", dict(labels=sorted(desired)))
    for name in (existing & LABELS.keys()) - desired:
        api(path + "/labels/" + name, "DELETE")
    if status in (ADDED, DUPLICATE):
        api(path, "PATCH", dict(state="closed", state_reason="completed"))


def check(event):
    issue = event["issue"]
    if (
        event["action"] != "labeled"
        or event["label"]["name"] != APPROVE
        or not issue["title"].casefold().startswith("[paper] ")
        or "pull_request" in issue
    ):
        raise PermissionError("An issue label event is required")
    sender = event["sender"]
    permission = api(
        "/collaborators/" + quote(sender["login"], safe="") + "/permission"
    )
    if sender["type"] != "User" or permission["permission"] not in {"admin", "write"}:
        raise PermissionError("Only repository writers may approve")
    latest = api("/issues/" + str(issue["number"]))
    if (
        latest["state"] != "open"
        or APPROVE not in labels(latest)
        or (latest.get("body") or "").splitlines()
        != (issue.get("body") or "").splitlines()
        or latest["title"] != issue["title"]
    ):
        raise PermissionError(
            "Submission modified, closed or approval withdrawn. Review again."
        )
    return latest


def stage(event):
    issue = check(event)
    path = ROOT.parent / "README.md"
    store = read(STORE) if (ROOT / STORE).exists() else {}
    text = path.read_text(encoding="utf8")
    try:
        status, result = incorporate(
            text, store, read("src/library.json")["papers"], issue, date.today()
        )
    except ValueError:
        status = INVALID
    if status != ADDED:
        mark(issue["number"], status)
        return
    if result != text:
        write(STORE, store)
        path.write_text(result, encoding="utf8")
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf8") as out:
        print("approved=true", file=out)


def main(mode, event):
    if mode == "setup":
        setup()
    elif mode == "pending":
        issue = api("/issues/" + str(event["issue"]["number"]))
        if issue["state"] == "open" and APPROVE not in labels(issue):
            mark(issue["number"], PENDING)
    elif mode == "stage":
        stage(event)
    elif mode == "check":
        check(event)
    elif mode == "complete":
        issue = check(event)
        mark(issue["number"], ADDED)
    else:
        raise ValueError("Unknown review operation")


if __name__ == "__main__":
    main(sys.argv[1], json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text()))
