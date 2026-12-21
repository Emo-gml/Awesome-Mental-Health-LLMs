import unittest
from datetime import date
from unittest.mock import patch

from feeds import relevant, update
from library import ROOT, combine, key, parse_readme, read


class LibraryTests(unittest.TestCase):
    def test_snapshot(self):
        readme = (ROOT.parent / "README.md").read_text()
        refs = list(parse_readme(readme))
        self.assertEqual(len(refs), readme.count("Paper]("))
        self.assertGreaterEqual(len(refs), 230)
        papers = combine(
            refs, {**read("data/arxiv.json"), **read("data/aclanthology.json")}
        )
        self.assertEqual(len({key(p["title"]) for p in papers}), len(papers))
        for paper in papers:
            self.assertTrue(paper["title"] and paper["tags"])
            self.assertRegex(paper["url"], "^https?://")
        psy = next(p for p in papers if p["title"].startswith("Psyche-R1:"))
        self.assertTrue(psy["resources"] and psy["links"])
        mental = next(p for p in papers if p["title"].startswith("Mental-LLM:"))
        self.assertIn("2307.14385", mental["url"])

    def test_multisession_paper(self):
        text = (ROOT.parent / "README.md").read_text()
        papers = combine(list(parse_readme(text)), read("data/arxiv.json"))
        matches = [p for p in papers if p["title"].startswith("Lyncia-o1:")]
        self.assertEqual(len(matches), 1)
        paper = matches[0]
        self.assertEqual(paper["date"], "2026-12-16")
        self.assertEqual(paper["url"], "https://arxiv.org/abs/2612.27068")
        self.assertTrue({"心理咨询", "长期交互", "模型训练"} <= set(paper["tags"]))
        self.assertTrue(paper["authors"] and paper["abstract"] and paper["links"])

    def test_multiline_entry(self):
        rows = list(
            parse_readme(
                "### 1.3 Models\n- (*arXiv'25*) A Title\n [[📝 Paper]( https://arxiv.org/pdf/2501.12345v2)]"
            )
        )
        self.assertEqual(rows[0]["url"], "https://arxiv.org/abs/2501.12345")
        self.assertEqual(rows[0]["tags"], ["多模态"])

    def test_topics(self):
        self.assertTrue(relevant("Psychiatry and large language models", ""))
        self.assertFalse(relevant("Mental health", "cognitive behavioral therapy"))
        self.assertFalse(relevant("Speech synthesis with LLMs", "realistic prosody"))

    @patch("builtins.print")
    def test_cache(self, _log):
        old = {"papers": {"prior": {}}, "sync": {"arXiv": "2026-09-10"}}
        item = {"title": "Mental health with LLMs", "url": "https://doi.org/example"}
        with (
            patch("feeds.europepmc", return_value=[item]),
            patch("feeds.arxiv", side_effect=OSError("test offline")),
        ):
            for _ in range(2):
                update(old, date(2026, 9, 12))
        self.assertEqual(len(old["papers"]), 2)
        self.assertIn("prior", old["papers"])
        self.assertEqual(old["sync"], {"PubMed": "2026-09-12", "arXiv": "2026-09-10"})
        with (
            patch("feeds.europepmc", side_effect=OSError()),
            patch("feeds.arxiv", side_effect=OSError()),
        ):
            with self.assertRaises(RuntimeError):
                update(old, date(2026, 9, 13))
