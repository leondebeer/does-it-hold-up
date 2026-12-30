"""Checks for the private publication-only view. All records are fictional."""
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_trace import read
from journal import ASSETS, build, document
from journal_checks import FIELDS


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.workspace = TemporaryDirectory()
        self.addCleanup(self.workspace.cleanup)
        self.folder = Path(self.workspace.name)
        self.reviewed = date(2026, 1, 15)
        self.sample = ASSETS / "example_portfolio.json"
        self.papers = read(self.sample)
        self.settings = read(ASSETS / "example_journal.json")

    def test_offline_page(self):
        internal = self.folder / "Internal"
        internal.mkdir()
        (internal / "portfolio.json").write_bytes(self.sample.read_bytes())
        build(self.folder, self.reviewed)
        page = (self.folder / "journal.html").read_text(encoding="utf-8")
        self.assertIn("3 publications · 2 papers assessed · 3 central claims", page)
        self.assertIn("1 of 2 as written", page)
        self.assertIn("1 with qualifications", page)
        self.assertEqual(page.count("0 unsupported"), 2)
        self.assertNotIn('id="awaiting"', page)
        self.assertFalse((self.folder / "DOIs-to-find.txt").exists())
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
        self.assertEqual(page.count("0 unsupported"), 1)
        self.assertIn("1 of 2 open", page)
        self.assertIn("Worth clarifying (1)", page)
        self.assertIn("&lt;example&gt;", page)
        self.assertIn("Internal/P001/article.pdf#page=4", page)

    def test_statistical_checks_are_separate_from_claims(self):
        path = self.folder / "Internal/statistics.tsv"
        path.parent.mkdir()
        baseline = document(self.papers, self.reviewed, self.folder)
        self.assertNotIn('class="stat-overview"', baseline)
        rows = ["\t".join(FIELDS),
                "P001\t4\tTable <2>\tp_compare\t.032\t<.001\tCheck & compare.\t.05\tWorth clarifying\tBoth below .05.",
                "P001\t5\tNote\tclarify\t-\t-\tDenominator?\t.05\tWorth clarifying\t",
                "P002\t3\tTable 1\tsum\t10 20\t30\tIncluded.\t.05\tVerified\tSum = 30."]
        path.write_text("\n".join(rows), encoding="utf-8")
        page = document(self.papers, self.reviewed, self.folder)
        self.assertIn("3 checks across 2 assessed papers", page)
        self.assertIn("2</b> Worth clarifying (1 paper)", page)
        self.assertIn("Worth clarifying (1)", page)
        self.assertIn("Table &lt;2&gt;", page)
        self.assertIn(".032 versus &lt;.001", page)
        self.assertIn("Check &amp; compare.", page)
        self.assertIn('data-group="stat-question"', page)
        self.assertEqual(baseline.split('<div class="counts">')[1].split("</section>")[0],
                         page.split('<div class="counts">')[1].split("</section>")[0])
        path.write_text("\n".join(rows[:3]).replace("P001", "P002"), encoding="utf-8")
        self.assertIn("Worth clarifying (2)", document(self.papers, self.reviewed, self.folder))

    def test_invalid_statistical_records(self):
        path = self.folder / "Internal/statistics.tsv"
        path.parent.mkdir()
        header = "\t".join(FIELDS) + "\n"
        row = "P001\t1\tText\texplained\t-\t-\tReason.\t.05\tExplained\t\n"
        for body in ("", row + row, row.replace("P001", "P003"), row.replace("P001", "P099"),
                     row.replace("Explained", "Verified"), row.replace("explained", "unknown"),
                     row.replace("Reason.", "")):
            with self.subTest(body=body), self.assertRaises(ValueError):
                path.write_text(header + body, encoding="utf-8")
                document(self.papers, self.reviewed, self.folder)

    def test_selection_and_missing_reference(self):
        internal = self.folder / "Internal"
        internal.mkdir()
        (internal / "portfolio.json").write_bytes(self.sample.read_bytes())
        ref = self.settings["awaiting"]["P004"]
        ref["doi"] = "https://doi.org/10.0000/example"
        (internal / "journal.json").write_text(json.dumps(self.settings), encoding="utf-8")
        build(self.folder, self.reviewed)
        page = (self.folder / "journal.html").read_text(encoding="utf-8")
        self.assertIn("3 full texts · 2 papers assessed · 3 central claims", page)
        self.assertIn("First author (2)", page)
        self.assertIn("Most cited (2)", page)
        self.assertIn("First author · Most cited · 1/3", page)
        self.assertIn("Most cited · 3/3", page)
        self.assertEqual(page.count('id="P001"'), 1)
        self.assertIn("1 awaiting full text", page)
        self.assertIn('download="DOIs-to-find.txt"', page)
        missing = (self.folder / "DOIs-to-find.txt").read_text(encoding="utf-8")
        self.assertIn(ref["first"], missing)
        self.assertIn(ref["doi"], missing)
        self.assertNotIn(self.papers["P001"]["ref"]["first"], missing)
        (self.folder / "journal.html").unlink()
        with self.assertRaises(FileExistsError):
            build(self.folder, self.reviewed)
        self.assertFalse((self.folder / "journal.html").exists())

    def test_evidence_links_and_context(self):
        p = self.papers["P001"]
        p["full_text_url"] = "https://example.org/text"
        p["comparison"] = {"url": "https://example.org/review", "label": "Related review",
                           "summary": "The review covered <other> routes."}
        p["where"] = "Table 9"
        pdf = self.folder / "Internal/P001/article.pdf"
        pdf.parent.mkdir(parents=True)
        pdf.touch()
        self.settings["title"] = "A & B"
        page = document(self.papers, self.reviewed, self.folder, self.settings)
        self.assertIn("<h1>A &amp; B</h1>", page)
        self.assertIn("The review covered &lt;other&gt; routes.", page)
        self.assertIn('href="https://example.org/review"', page)
        self.assertIn('href="https://example.org/text"', page)
        self.assertNotIn('article.pdf#page=9', page)
        self.assertIn("1 with qualifications", page)
        p["comparison"]["url"] = "javascript:void(0)"
        with self.assertRaises(ValueError):
            document(self.papers, self.reviewed, self.folder, self.settings)

    def test_selection_rejects_ambiguous_records(self):
        for change in ({"first_author": ["P009"]}, {"most_cited": ["P002", "P002"]},
                       {"awaiting": {"P001": self.papers["P001"]["ref"]}},
                       {"awaiting": {"P009": self.papers["P001"]}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                document(self.papers, self.reviewed, self.folder, change)
        self.papers["P001"]["ref"]["doi"] = "https://doi.org/10.0000/Example"
        self.settings["awaiting"]["P004"]["doi"] = "https://doi.org/10.0000/example"
        with self.assertRaises(ValueError):
            document(self.papers, self.reviewed, self.folder, self.settings)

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
