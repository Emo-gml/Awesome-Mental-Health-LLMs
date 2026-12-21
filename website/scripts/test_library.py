import unittest
from datetime import date
from unittest.mock import patch

from feeds import relevant, update
from library import ROOT, combine, key, parse_readme, read


class LibraryTests(unittest.TestCase):
    def test_readme_discoveries(self):
        from library import curated_text
        from sync_readme import render

        base = (
            "<details open>\n<summary><strong>🆕 Update v1.11 · 1 paper</strong> — Multi-Session Counseling</summary>\n\n"
            "- **Lyncia-o1: Counseling**\n  *arXiv 2026*\n"
            "  [📄 Paper](https://arxiv.org/abs/2612.27068)\n\n</details>\n"
        )
        row = dict(
            source="arXiv",
            title="Mental health & LLMs | [x] <br>",
            date="2026-12-11",
            venue="arXiv",
            tags=["心理咨询", "模型训练"],
            url="https://arxiv.org/abs/2612.12345",
        )
        day = date(2026, 12, 21)
        self.assertEqual(render(base, [], day), base)
        first = render(
            base,
            [
                row,
                dict(
                    row,
                    title="Lyncia-o1: Counseling",
                    url="https://arxiv.org/abs/2612.23456",
                ),
                dict(
                    row, title="Other title", url="https://arxiv.org/pdf/2612.27068v2"
                ),
            ],
            day,
        )
        self.assertIn("v1.12 · 1 paper", first)
        self.assertEqual(first.count("<details"), 2)
        self.assertNotIn("Automatic discoveries", first)
        self.assertIn("*arXiv 2026* · `Counseling` · `Model Training`", first)
        self.assertEqual(first.count("[📄 Paper]("), 2)
        self.assertIn("&#124;", first)
        self.assertIn("&lt;br&gt;", first)
        self.assertEqual(
            list(parse_readme(curated_text(first))), list(parse_readme(base))
        )
        self.assertEqual(render(first, [row], date(2026, 12, 22)), first)
        new = dict(
            row,
            title="LLM evaluation",
            source="PubMed",
            venue="JMIR",
            url="https://doi.org/10.1000/a(b)",
        )
        second = render(first, [row, new], day)
        self.assertIn("v1.13 · 1 paper", second)
        self.assertEqual(len(list(parse_readme(second))), 3)
        self.assertEqual(render(second, [row, new], day), second)
        with self.assertRaises(ValueError):
            render(base, [dict(row, url="https://example.org/")], day)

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
