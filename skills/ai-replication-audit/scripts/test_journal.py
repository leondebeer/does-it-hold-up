"""Checks for the private publication-only view. All records are fictional."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_trace import read
from journal import ASSETS, build, document


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.workspace = TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.folder = Path(self.workspace.name)
        self.reviewed = date(2026, 1, 15)
        self.sample = ASSETS / "example_portfolio.json"
        self.papers = read(self.sample)

    def test_offline_page(self):
        internal = self.folder / "Internal"
        internal.mkdir()
        (internal / "portfolio.json").write_bytes(self.sample.read_bytes())
        build(self.folder, self.reviewed)
        page = (self.folder / "journal.html").read_text(encoding="utf-8")
        self.assertIn("2 publications · 1 paper assessed · 2 central claims", page)
        self.assertIn("1 of 2 as written", page)
        self.assertIn("1 with qualifications", page)
        self.assertEqual(page.count("0 unsupported"), 1)
        self.assertIn("Commentary · Unscored", page)
        self.assertIn("Worth clarifying (1)", page)
        self.assertIn("What the authors propose for future research", page)
        self.assertNotIn("Open PDF", page)
        with self.assertRaises(FileExistsError):
            build(self.folder, self.reviewed)

    def test_flags_and_claims_are_separate(self):
        p = self.papers["P001"]
        p["flags"] *= 2
        p["claims"][0]["assessments"][2] = "Unsupported"
        p["claims"][1]["assessments"][2] = "Undetermined"
        p["short"] = "<example>"
        folder = self.folder / "Internal/P001"
        folder.mkdir(parents=True)
        (folder / "article.pdf").touch()
        page = document(self.papers, self.reviewed, self.folder)
        self.assertIn("1 unsupported", page)
        self.assertNotIn("0 unsupported", page)
        self.assertIn("1 of 2 open", page)
        self.assertIn("Worth clarifying (1)", page)
        self.assertIn("&lt;example&gt;", page)
        self.assertIn("Internal/P001/article.pdf#page=4", page)

    def test_reject_invalid_input(self):
        for mutation in ("id", "url", "duplicate", "full", "unknown"):
            with self.subTest(mutation=mutation):
                papers = read(self.sample)
                p = papers["P001"]
                if mutation == "id":
                    p["id"] = "../file"
                elif mutation == "url":
                    p["ref"]["doi"] = "javascript:void(0)"
                elif mutation == "duplicate":
                    p["claims"] *= 2
                elif mutation == "full":
                    p["claims"][0]["assessments"][0] = "Reproduced"
                else:
                    p["claims"][0]["assessments"][2] = "invalid"
                with self.assertRaises(ValueError):
                    document(papers, self.reviewed, self.folder)
