"""Fictional reviews from the questionnaire through final errata and native files."""
import json
from pathlib import Path
import tempfile
import unittest

from author_review import build, prepare
from check_package import sha
from export_paper import export, freeze_handoff
from receipts import receipt, snapshot
from test_author_review import embedded, sample


class ExportTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name)
        self.dest = self.root / "Papers" / "Demo"
        self.dest.parent.mkdir()
        self.source = self.root / "handoff.json"
        self.original = b"# Trips\r\nmean(distance)\r\n"
        (self.root / "trips.R").write_bytes(self.original)
        (self.root / "trips-updated.R").write_text("# Correction. Exclude missing trips\nmean(distance, na.rm=TRUE)")
        (self.root / "survey.csv").write_text("DO NOT COPY")
        (self.root / "README.md").write_text("Use the local travel survey and run trips-updated.R.")
        self.spec = dict(
            paper="Demo", title="An imaginary train", journal="Example", author="Fictional authors",
            doi="10.0000/train", as_of="2026-03-04", revision=1, review="index.html",
            summary=[dict(ids=["q3"], claims=["C1"], dimensions=["R1"],
                          text="The increase in journeys is uncertain. The two surveys used different routes.")],
            entries=[dict(ids=["q3"], heading="Sample coverage", location="Table 3, page 5",
                          body="The paper reports an increase. Different routes were sampled, so the change is uncertain."),
                     dict(ids=["q2", "q7"], heading="Rounding", location="Tables 1 and 2",
                          body="The tables report 20%. The counts give 21%. The ordering is unchanged.",
                          tables=[[["Group", "Printed", "Corrected"], ["A", "20%", "21%"]]]),
                     dict(ids=["q1"], heading="Trip count", location="Figure 1",
                          body="The figure counts cancelled trips. Excluding them leaves the trend intact.")],
            replication=dict(readme="README.md", scripts=[dict(original="trips.R", updated="trips-updated.R", items=["q1"],
                                                              marker="Exclude missing trips")]))
        data = sample()
        paper = data["papers"]["Demo"]
        paper["doi"] = self.spec["doi"]
        cards = paper["cards"]
        for i, impact in enumerate(["label", "substantial", "none", "label", "holds", "label", "none"], 2):
            cards["q"+str(i)] = dict(cards["q1"], impact=impact, topic="Item " + str(i))
        cards["q8"]["correction"] = dict(kind="analysis", target="Controls", state="pending",
                                         summary="Waiting for permission.", trace="Local record")
        html = build(*prepare(data), data["date"])
        (self.root / "index.html").write_text(html, encoding="utf-8")
        item = embedded(html, "data")["Demo"]
        answers = item["seeds"]
        for key in ("q1", "q3", "q8"):
            answers[key].update(issue="Agree", vote="Agree", note="PRIVATE NOTE")
        answers["q4"].update(issue="Disagree", vote="Agree")
        answers["q5"].update(flag="PRIVATE OBJECTION")
        saved = dict(version=item["key"], last="q1", answers=answers, dim=0, subject="", group="subject",
                     notes={"C1": "PRIVATE COMMENT"})
        book = dict(version=embedded(html, "contract")["version"], paper="Demo", papers={"Demo": saved})
        (self.root / "responses.json").write_text(json.dumps(dict(revision=1, book=book)), encoding="utf-8")

    def run_export(self):
        self.source.write_text(json.dumps(self.spec), encoding="utf-8")
        export(self.source, self.dest)

    def test_scored_handoff_freezes_prose_date_and_all_copied_inputs(self):
        # A linked historical ledger needs the same handoff check as a new audit.
        author = self.root / "author"
        author.mkdir()
        for name in ("index.html", "responses.json"):
            (self.root / name).rename(author / name)
        self.spec["review"] = "author/index.html"
        self.spec["data_credit"] = "The travel survey supplied the data."
        (self.root / "claims.json").write_text(json.dumps(
            dict(papers=[dict(id="Demo", review_mode="historical")])), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "stale handoff"):
            self.run_export()
        saved = freeze_handoff(self.source)
        self.assertEqual(saved, freeze_handoff(self.source))
        self.assertFalse(self.dest.exists())
        self.assertEqual(set(json.loads(saved.read_text(encoding="utf-8"))["files"]),
                         {"README.md", "trips.R", "trips-updated.R"})
        for obj, key in ((self.spec["summary"][0], "text"), (self.spec["entries"][1], "body"),
                         (self.spec, "as_of"), (self.spec, "data_credit")):
            old = obj[key]
            obj[key] = "2026-03-05" if key == "as_of" else "An unreviewed statement."
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "stale handoff"):
                self.run_export()
            obj[key] = old
        for name in ("README.md", "trips.R", "trips-updated.R"):
            path = self.root / name
            old = path.read_bytes()
            path.write_bytes(old + b"\n# Changed after review\n")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "stale handoff"):
                self.run_export()
            path.write_bytes(old)
        self.assertFalse(self.dest.exists())
        self.assertFalse(list(author.glob("export-*.json")))
        self.spec["summary"][0]["text"] = "The routes differ, so the increase remains uncertain."
        self.source.write_text(json.dumps(self.spec), encoding="utf-8")
        self.assertNotEqual(saved, freeze_handoff(self.source))
        self.run_export()
        self.assertTrue(saved.exists())
        self.assertIn("The routes differ", (self.dest / "Errata.md").read_text(encoding="utf-8"))

    def test_review_to_paper(self):
        self.run_export()
        self.assertEqual({p.name for p in self.dest.iterdir()}, {"Errata.pdf", "Errata.md", "Updated replication"})
        folder = self.dest / "Updated replication"
        self.assertEqual({p.name for p in folder.iterdir()}, {"trips.R", "trips-updated.R", "README.md"})
        self.assertEqual((folder / "trips.R").read_bytes(), self.original)
        self.assertTrue((self.dest / "Errata.pdf").read_bytes().startswith(b"%PDF-"))
        md = (self.dest / "Errata.md").read_text(encoding="utf-8")
        self.assertTrue(md.startswith("# Errata\n\n**Audit date** · 4 March 2026"))
        self.assertIn("https://doi.org/10.0000/train", md)
        self.assertIn("| A | 20% | 21% |", md)
        self.assertNotRegex(md, r"PRIVATE|automatic|agreed|grade|q[1-8]|(?i:\berrors?\b)|R[123]")
        self.assertEqual(md.count("**Reproducibility**"), 4)
        self.assertIn("**Rigor of inference**", md)
        self.assertIn("**Robustness**", md)
        expected = ["What the evidence supports", "Major issues", "Minor issues", "Labeling issues"]
        self.assertEqual([h for h in md.splitlines() if h.startswith("## ")][1:], ["## " + h for h in expected])
        with self.assertRaises(ValueError):
            self.run_export()

    def test_optional_credit_follows_tables_and_paginates(self):
        from render_errata import credit_blocks, draw, fonts, paginate
        fonts()
        credit = " ".join("Travel survey record %d." % i for i in range(500))
        self.spec["data_credit"] = credit
        self.run_export()
        md = (self.dest / "Errata.md").read_text(encoding="utf-8")
        self.assertTrue(md.endswith("| A | 20% | 21% |\n\n## Data source\n\n" + credit + "\n"))
        pages = paginate([], list(credit_blocks(credit)))
        self.assertGreater(len(pages), 1)
        self.assertTrue(all(draw(page) >= 49 for page in pages))
        words = [word for page in pages for _, line in page[2][0].blPara.lines for word in line]
        self.assertEqual(words, credit.split())

    def test_data_credit_rejects_private_or_malformed_content(self):
        for credit in (None, [], "", "one\ntwo", "<img>", "Use 21%.", "access_token=hidden-value",
                       "File at /home/analyst/data"):
            self.spec["data_credit"] = credit
            with self.subTest(credit=credit), self.assertRaises(ValueError):
                self.run_export()
            self.assertFalse(self.dest.exists())

    def test_first_package_includes_edits_to_private_scripts(self):
        self.spec["replication"]["kind"] = "original"
        note = ("I prepared this package for the audit from my original analysis files. "
                "Request the travel survey from the panel provider and run trips-updated.R.")
        (self.root / "README.md").write_text(note, encoding="utf-8")
        self.run_export()
        self.assertEqual({p.name for p in self.dest.iterdir()}, {"Errata.pdf", "Errata.md", "Replication"})
        folder = self.dest / "Replication"
        self.assertEqual({p.name for p in folder.iterdir()}, {"trips.R", "trips-updated.R", "README.md"})
        self.assertEqual((folder / "trips.R").read_bytes(), self.original)
        self.assertEqual((folder / "README.md").read_text(encoding="utf-8"), note)

    def test_updated_package_can_refer_to_restricted_code(self):
        note = "Version 1 of the public deposit explains how to request the restricted script."
        (self.root / "README.md").write_text(note, encoding="utf-8")
        self.spec["replication"].update(kind="updated", scripts=[], blocked=note)
        self.run_export()
        folder = self.dest / "Updated replication"
        self.assertEqual({p.name for p in folder.iterdir()}, {"README.md"})
        self.assertEqual((folder / "README.md").read_text(encoding="utf-8"), note)
        self.assertFalse((self.dest / "Replication").exists())

    def test_manual_notebook_is_tied_to_decisions_and_receipt(self):
        original = self.root / "travel.ipynb"
        revised = self.root / "travel-fixed.ipynb"
        original.write_text('{"cells":[]}', encoding="utf-8")
        revised.write_text('{"cells":[{"cell_type":"markdown","source":["Check trips"]}]}', encoding="utf-8")
        manual = [dict(path=p.name, role=role, reviewed_by="Fictional reviewer", approved=True,
                       permitted=True, sha256=sha(p))
                  for p, role in ((original, "original"), (revised, "updated"))]
        self.spec["replication"].update(kind="original", scripts=[], manual=manual)
        (self.root / "README.md").write_text("Run travel-fixed.ipynb.")
        for items in ([], ["q4"]):
            manual[1].update(items=items)
            with self.assertRaisesRegex(ValueError, "revised script"):
                self.run_export()
            self.assertFalse(self.dest.exists())
        manual[1].update(items=["q1"])
        self.run_export()
        path = self.dest / "Replication" / revised.name
        self.assertEqual(path.read_bytes(), revised.read_bytes())
        source = self.root / "index.html"
        args = source, snapshot(source), self.dest, "Demo", 1, "original", {"q1", "q2", "q3", "q7"}
        receipt(*args, as_of=self.spec["as_of"])
        with self.assertRaisesRegex(ValueError, "receipt"):
            receipt(*args, as_of="2026-03-05")
        path.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "receipt"):
            receipt(*args, as_of=self.spec["as_of"])

    def test_technical_repair_with_no_erratum(self):
        self.spec.update(checks="final.json", entries=[],
                         summary=dict(ids=[], approved=True, text="Trips increased on both routes."))
        del self.spec["review"], self.spec["revision"]
        (self.root / "final.json").write_text(json.dumps(dict(
            paper="Demo", as_of=self.spec["as_of"], doi=self.spec["doi"], checks=[])))
        (self.root / "trips-updated.R").write_text("# Repair. Relative path\nmean(distance)\n")
        item = self.spec["replication"]["scripts"][0]
        del item["items"]
        repair = dict(kind="path", approved=True, reason="Use a relative path to the same travel file.")
        item.update(marker="Relative path", technical=repair)
        for changes in (dict(approved=False), dict(kind="analysis"), dict(reason="")):
            item["technical"] = dict(repair, **changes)
            with self.assertRaisesRegex(ValueError, "path or environment"):
                self.run_export()
        item["technical"] = repair
        self.run_export()
        md = (self.dest / "Errata.md").read_text(encoding="utf-8")
        self.assertIn("Trips increased on both routes.", md)
        self.assertNotIn("Relative path", md)
        self.assertNotIn("Minor issues", md)
        self.assertTrue((self.dest / "Updated replication/trips-updated.R").is_file())

    def test_unconfirmed_package_history_leaves_no_export(self):
        for kind in ("", "unknown", "../Replication", None, False, []):
            self.spec["replication"]["kind"] = kind
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "original or updated"):
                self.run_export()
            self.assertFalse(self.dest.exists())

    def test_issue_tags_follow_the_evidence(self):
        from export_paper import issue_dimensions
        row = {"dimensions": ["R1", "R2", "R3"]}
        for choice in ({}, {"dimensions": []}, {"dimensions": ["R4"]},
                       {"dimensions": ["R2", "R2"]}):
            with self.assertRaises(ValueError):
                issue_dimensions(choice, [row])
        self.assertEqual(issue_dimensions({"dimensions": ["R3", "R2"]}, [row]), ["R2", "R3"])
        self.assertEqual(issue_dimensions({}, [{"dimensions": ["R2"]}]), ["R2"])
        with self.assertRaises(ValueError):
            issue_dimensions({"dimensions": ["R3"]}, [row, {"dimensions": ["R1"]}])
        self.spec["entries"][0]["dimensions"] = ["R3"]
        with self.assertRaises(ValueError):
            self.run_export()

    def test_summary_without_major_issues_is_tied_to_the_reviewed_entries(self):
        from export_paper import major_summary
        selected = {"q1": ("Labeling error", {})}
        for ids in ([], ["q2"], ["q1", "q2"]):
            with self.assertRaises(ValueError):
                major_summary(dict(ids=ids, text="Old reader text."), selected)
        self.assertEqual(major_summary(dict(ids=["q1"], text="The trend holds."), selected),
                         "The trend holds.")
        self.assertEqual(major_summary([], {}), "No issues are listed here.")
        for approval in ({}, {"approved": False}, {"approved": "yes"}):
            with self.assertRaisesRegex(ValueError, "separate author approval"):
                major_summary(dict(ids=[], text="Trip counts increased.", **approval), {})

    def test_major_summary_links(self):
        part = self.spec["summary"][0]
        for change in (dict(ids=["q1"]), dict(ids=["q2"]), dict(ids=["q4"]), dict(ids=["q3", "q8"]),
                       dict(claims=["C2"]), dict(dimensions=[]), dict(dimensions=["R2"]),
                       dict(dimensions=["R1", "R2"]), dict(text="")):
            self.spec["summary"] = [{**part, **change}]
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_export()
        for summary in ([], [part, part], "An unlinked summary"):
            self.spec["summary"] = summary
            with self.subTest(summary=summary), self.assertRaises(ValueError):
                self.run_export()
        self.assertFalse(self.dest.exists())

    def test_declined_flagged_supported_pending_and_duplicate(self):
        for key in ("q4", "q5", "q6", "q8", "q1", "unknown"):
            self.spec["entries"][1]["ids"] = ["q2", "q7", key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_export()
            self.assertFalse(self.dest.exists())

    def test_declined_edit_excludes_an_accepted_finding(self):
        path = self.root / "responses.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["book"]["papers"]["Demo"]["answers"]["q1"].update(issue="Agree", vote="Disagree")
        path.write_text(json.dumps(doc), encoding="utf-8")
        with self.assertRaises(ValueError):
            self.run_export()
        self.assertFalse(self.dest.exists())
        self.spec["entries"].pop()
        with self.assertRaisesRegex(ValueError, "revised script"):
            self.run_export()
        self.spec["replication"]["scripts"] = [dict(original="trips.R")]
        (self.root / "README.md").write_text("Run trips.R.")
        self.run_export()
        self.assertFalse((self.dest / "Updated replication/trips-updated.R").exists())
        self.assertNotIn("Trip count", (self.dest / "Errata.md").read_text(encoding="utf-8"))

    def test_stale_wrong_paper_and_missing_decision(self):
        for name, value in (("revision", 2), ("doi", "10.0000/other"), ("entries", [])):
            original = self.spec[name]
            self.spec[name] = value
            with self.subTest(field=name), self.assertRaises(ValueError):
                self.run_export()
            self.spec[name] = original
        self.assertFalse(self.dest.exists())

    def test_table_errors_leave_no_partial_export(self):
        for row in (["A"], ["A", "Printed", "Too long" * 80]):
            self.spec["entries"][1]["tables"][0][-1] = row
            with self.assertRaises(ValueError):
                self.run_export()
            self.assertEqual(list(self.dest.parent.iterdir()), [])

    def test_multipage_table_repeats_header_and_preserves_all_rows(self):
        from render_errata import fonts, grid, para, split_tables
        fonts()
        rows = [["Line", "Trips"]] + [[str(i), str(i * 5)] for i in range(1, 41)]
        parts = [(para("A"), 2), (para("B"), 5), (para("C"), 6), (grid(rows), 6)]
        blocks = list(split_tables(parts, "A", [(para("Title"), 14)]))
        self.assertGreater(len(blocks), 1)
        actual = []
        for block in blocks:
            cells = block[-2][0]._cellvalues
            self.assertEqual(cells[0], rows[0])
            actual.extend(cells[1:])
        self.assertEqual(actual, rows[1:])
        self.spec["entries"][0]["tables"] = [rows]
        self.run_export()
        self.assertIn("| 40 | 200 |", (self.dest / "Errata.md").read_text(encoding="utf-8"))

    def test_oversize_paragraph_fails_with_actionable_error(self):
        self.spec["entries"][0]["body"] = "This is a long explanation. " * 600
        with self.assertRaisesRegex(ValueError, "Shorten the long explanation"):
            self.run_export()
        self.assertFalse(self.dest.exists())

    def test_reconciled_record_without_major_errors(self):
        del self.spec["review"], self.spec["revision"]
        self.spec.update(entries=self.spec["entries"][2:], checks="final.json", summary="The trend stands.")
        row = dict(id="q1", category="Minor issue", dimensions=["R1"], erratum=dict(status="agreed", text="Exclude cancelled trips."))
        checks = dict(as_of=self.spec["as_of"], doi=self.spec["doi"], paper="Demo", checks=[row])
        record = self.root / "final.json"
        record.write_text(json.dumps(checks))
        self.run_export()
        md = (self.dest / "Errata.md").read_text(encoding="utf-8")
        self.assertIn("The issues listed here leave the main findings unchanged.", md)
        self.assertNotIn("The trend stands.", md)
        self.assertIn("The figure counts cancelled trips.", md)
        self.assertNotIn("## Major issues", md)
        self.dest = self.dest.with_name("Another")
        row["erratum"]["status"] = "automatic"
        record.write_text(json.dumps(checks))
        with self.assertRaises(ValueError):
            self.run_export()
