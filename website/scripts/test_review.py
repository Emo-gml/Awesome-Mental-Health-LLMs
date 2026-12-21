"""Offline checks: no network calls or public issues."""

import copy
import json
import os
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import review
import library


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.issue = {
            "number": 123,
            "title": "[Paper] Test submission",
            "state": "open",
            "labels": [{"name": review.APPROVE}, {"name": review.PENDING}],
            "body": """### MindLit paper
Title: Test paper on LLMs & counseling
URL: https://doi.org/10.0000/example
Year: 2024
Venue: Example conference
Topic: Counseling
Authors: A; B
Code: https://github.com/example/example
Relevance: Example only""",
        }
        self.event = {
            "issue": copy.deepcopy(self.issue),
            "action": "labeled",
            "label": {"name": review.APPROVE},
            "sender": {"type": "User", "login": "reviewer"},
        }
        self.start = (library.ROOT.parent / "README.md").read_text()
        self.requests = []
        self.role = "write"

    def mock_api(self, path, method="GET", data=None):
        self.requests.append((path, method, data))
        if path == "/collaborators/reviewer/permission":
            return {"permission": self.role}
        if path == "/issues/123":
            if method == "PATCH":
                self.issue["state"] = data["state"]
            return copy.deepcopy(self.issue)
        if path == "/issues/123/labels" and method == "POST":
            self.issue["labels"].extend({"name": n} for n in data["labels"])
        elif path.startswith("/issues/123/labels/") and method == "DELETE":
            self.issue["labels"] = [
                l for l in self.issue["labels"] if l["name"] != path.split("/")[-1]
            ]
        else:
            self.fail(f"Unexpected API operation {method} {path}")

    def test_form_validation(self):
        for field, other in [
            ("https://doi.org/10.0000/example", "http://invalid.test/demo"),
            ("https://github.com/example/example", "javascript:alert(1)"),
            ("Topic: Counseling", "Topic: invalid"),
            ("Year: 2024", "Year: 3000"),
            ("Authors: A; B", "Authors: A\nTitle: Unexpected"),
        ]:
            with self.assertRaises(ValueError):
                review.parse(self.issue["body"].replace(field, other))
        self.assertEqual(
            review.parse(self.issue["body"].replace("\n", "\r\n"))["authors"],
            ["A", "B"],
        )

    def test_review_required(self):
        with patch.object(review, "api", self.mock_api):
            for role in ["read", "none"]:
                self.role = role
                with self.assertRaises(PermissionError):
                    review.check(self.event)
            self.role = "admin"
            self.assertEqual(review.check(self.event)["number"], 123)
            for overrides in [
                {"state": "closed"},
                {"body": "changed after approval"},
                {"labels": []},
            ]:
                with (
                    patch.dict(self.issue, overrides),
                    self.assertRaises(PermissionError),
                ):
                    review.check(self.event)
            with self.assertRaises(PermissionError):
                review.check(dict(self.event, action="opened"))
            with self.assertRaises(PermissionError):
                review.check(dict(self.event, label={"name": "paper-pending"}))

    def test_duplicate(self):
        for existing in [
            dict(url="https://doi.org/10.0000/EXAMPLE", title="Another title"),
            dict(url="https://example.org/a", title="Test paper on LLMs counseling"),
        ]:
            status, text = review.incorporate(
                self.start, {}, [existing], self.issue, date.today()
            )
            self.assertEqual(status, review.DUPLICATE)
            self.assertEqual(text, self.start)

    def test_queue(self):
        self.issue["labels"] = []
        with patch.object(review, "api", self.mock_api):
            review.main("pending", dict(self.event, action="opened"))
            self.assertEqual(review.labels(self.issue), {review.PENDING})
            self.assertEqual(self.issue["state"], "open")

    def test_approval_to_library(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "website"
            (root / "data").mkdir(parents=True)
            (root / "src").mkdir()
            readme = root.parent / "README.md"
            readme.write_text(self.start)
            for name in ("aclanthology", "arxiv"):
                (root / "data" / (name + ".json")).write_text("{}")
            (root / "feed.json").write_text('{"sync":{},"papers":{}}')
            out = root / "outputs"
            with (
                patch.object(review, "api", self.mock_api),
                patch.object(library, "ROOT", root),
                patch.object(review, "ROOT", root),
                patch.dict(os.environ, {"GITHUB_OUTPUT": str(out)}),
            ):
                library.main(False)
                review.main("stage", self.event)
                review.main("check", self.event)
                self.assertIn("approved=true", out.read_text())
                self.assertEqual(self.issue["state"], "open")
                library.main(False)
                papers = json.loads((root / "src/library.json").read_text())["papers"]
                found = [
                    p for p in papers if p["url"] == "https://doi.org/10.0000/example"
                ]
                self.assertEqual(len(found), 1)
                self.assertEqual(found[0]["authors"], ["A", "B"])
                self.assertIn("心理咨询", found[0]["tags"])
                self.assertIn("Code", found[0]["links"][0]["name"])
                self.assertIn("LLMs &amp; counseling", readme.read_text())
                review.main("stage", self.event)
                self.assertEqual(
                    readme.read_text().count("https://doi.org/10.0000/example"), 1
                )
                review.main("complete", self.event)
                self.assertEqual(self.issue["state"], "closed")
                self.assertIn(review.ADDED, review.labels(self.issue))
                self.assertNotIn(review.PENDING, review.labels(self.issue))
