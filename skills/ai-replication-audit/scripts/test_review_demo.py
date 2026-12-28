"""Integration checks use one simulated questionnaire and fresh reader folders."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from check_trace import digest, read
from bind_review import bind
from export_paper import export
from review_server import Store, read_contract
from receipts import snapshot
from dashboard import build
from review_demo import example
from PIL import Image


class ReviewedExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name)
        cls.root = cls.folder / "My Audit"
        example(cls.root)
        cls.ledger = cls.root / "Internal/ledger"
        cls.card = read(cls.ledger / "card.json")

    def setUp(self):
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.out = Path(work.name)
        self.links = read(self.ledger / "links.json")
        self.paper = self.out / "Papers/P001"
        (self.out / "Audit/P001").mkdir(parents=True)

    def rebuild(self):
        build(self.card, self.links, self.out, self.ledger / "claims.json")

    def test_fictional_saved_review_resumes_and_withdraws_edit(self):
        old = self.root / "Internal/previous"
        self.assertIn("Group sizes", (old / "Papers/P001/Errata.md").read_text("utf8"))
        for p in ("index.html", "Audit/P001/index.html", "Papers/P001/Errata.md"):
            body = (self.root / p).read_text("utf8")
            self.assertNotIn("Group sizes", body)
            self.assertNotIn("Each group had 500 respondents", body)
            self.assertNotIn("responses.json", body)
        evidence = (self.root / "Audit/P001/index.html").read_text("utf8")
        for label in ("Reproducibility · Reproduced</b>", "Robustness · Undetermined", "Rigor · Supported</b>", "8.17 points", "simulated reviews"):
            self.assertIn(label, evidence)
        self.assertIn("Difference in support", (self.root / "Papers/P001/Errata.md").read_text("utf8"))
        self.assertEqual((self.root / "scorecard.png").read_bytes(), (old / "scorecard.png").read_bytes())
        with Image.open(self.root / "scorecard.png") as image:
            self.assertEqual(self.card["date"], image.text["Audit date"])
        self.assertEqual(len(list((self.ledger / "author").glob("export-*.json"))), 2)
        archived = sorted((self.ledger / "author").glob("decisions-*.json"))
        self.assertEqual([read(path)["book"]["papers"]["P001"]["answers"]["q1"]["vote"]
                          for path in archived], ["Agree", "Disagree"])
        self.assertEqual(self.card["papers"][0]["claims"][0]["points"], [100, None, 100])

    def test_caption_correction_preserves_exact_reproduction(self):
        for name in ("first.json", "second.json"):
            review = read(self.ledger / name)
            self.assertEqual(review["issues"]["label"]["severity"], "Labeling error")
            self.assertEqual(review["judgments"]["C1/reproducibility"]["points"], 100)
        self.assertEqual(read(self.ledger / "claims.json")["papers"][0]["claims"], self.card["papers"][0]["claims"])
        for root in (self.root, self.root / "Internal/previous"):
            errata = (root / "Papers/P001/Errata.md").read_text("utf8")
            self.assertIn("Labeling issues", errata)
            self.assertIn("The caption says seven points. The two shares differ by eight percentage points.", errata)
            with Image.open(root / "scorecard.png") as image:
                self.assertIn("Reproducibility Reproduced, Robustness Undetermined, Rigor Supported.", image.text["Description"])

    def test_withheld_explanation_hides_judgment_across_reader_outputs(self):
        shutil.copytree(self.root / "Papers/P001", self.paper)
        detail = self.links["2024 Transit survey"]["claims"]["C1"]
        detail["reason_items"][0] = ["q1"]  # Declined in the saved review.
        self.rebuild()
        for name in ("index.html", "Audit/P001/index.html"):
            text = (self.out / name).read_text(encoding="utf8")
            self.assertIn("Withheld", text)
            self.assertNotIn("Reproduced", text)
            if name == "index.html":
                totals = text.split("<thead>", 1)[1].split("</thead>", 1)[0]
                self.assertEqual(re.findall(r"<strong>(\d+)</strong>", totals), ["1", "0", "0", "2"])
        with Image.open(self.out / "scorecard.png") as image:
            self.assertIn("Reproducibility Withheld, Robustness Undetermined, Rigor Supported",
                          image.text["Description"])
        self.assertNotIn("withheld", self.card["papers"][0]["claims"][0])

    def test_old_attachments_and_mixed_revisions_block_every_output(self):
        old = self.root / "Internal/previous/Papers/P001"
        shutil.copytree(old, self.paper)
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.rebuild()
        for name in ("Errata.pdf", "Errata.md"):
            shutil.copyfile(self.root / "Papers/P001" / name, self.paper / name)
            if name == "Errata.pdf":
                with self.assertRaisesRegex(ValueError, "receipt"):
                    self.rebuild()
        self.assertFalse((self.out / "Audit/P001/index.html").exists())
        self.assertFalse((self.out / "scorecard.png").exists())
        self.rebuild()
        self.assertTrue((self.out / "index.html").is_file())

    def test_other_audit_date_cannot_reuse_a_receipt(self):
        shutil.copytree(self.root / "Papers/P001", self.paper)
        self.card = dict(self.card, date="2025-01-01")
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.rebuild()
        self.assertFalse((self.out / "index.html").exists())

    def test_mutated_file_or_added_file_blocks_dashboard(self):
        shutil.copytree(self.root / "Papers/P001", self.paper)
        for name in ("Replication/run.py", "Replication/README.md", "Errata.pdf", "Errata.md", "extra.csv"):
            path = self.paper / name
            path.write_bytes(b"Unreviewed attachment")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "receipt"):
                self.rebuild()
            if name != "extra.csv":
                shutil.copyfile(self.root / "Papers/P001" / name, path)
        self.assertFalse((self.out / "index.html").exists())

    def test_reviewed_zip_and_wrong_kind_cannot_bypass_receipt(self):
        shutil.copytree(self.root / "Papers/P001", self.paper)
        entry = next(iter(self.links.values()))
        entry["package"] = "old.zip"
        with self.assertRaisesRegex(ValueError, "ZIP"):
            self.rebuild()
        del entry["package"]
        entry["package_kind"] = "updated"
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.rebuild()

    def copy_ledger(self):
        internal = self.out / "Internal"
        shutil.copytree(self.root / "Internal", internal)
        self.ledger = internal / "ledger"
        return internal / "P001-handoff.json"

    def test_navigation_preserves_receipt_and_changed_vote_does_not(self):
        self.copy_ledger()
        shutil.copytree(self.root / "Papers/P001", self.paper)
        html = self.ledger / "author/index.html"
        store = Store(html.parent, read_contract(html.read_bytes()))
        frozen = snapshot(html)
        prior = store.previous.read_bytes()
        doc = store.read()
        doc["book"]["papers"]["P001"]["last"] = "q3"
        store.save(doc)
        self.assertEqual(snapshot(html), frozen)
        self.assertEqual(store.previous.read_bytes(), prior)
        self.rebuild()
        doc = store.read()
        doc["book"]["papers"]["P001"]["answers"]["q1"]["vote"] = "Agree"
        store.save(doc)
        self.assertNotEqual(snapshot(html), frozen)

    def test_check_changes_invalidate_review_and_old_approval(self):
        handoff = self.copy_ledger()
        def amend(name, transform):
            path = self.ledger / (name + ".json")
            data = read(path)
            transform(data)
            path.write_text(json.dumps(data), encoding="utf-8")
            return data
        def revised(checks):
            caption = checks["checks"][2]
            caption.update(maintained="6.0 percentage points")
            caption["raw"]["maintained"] = "6.0"
        checks = amend("checks", revised)
        with self.assertRaisesRegex(ValueError, "evidence|checks|review|return|digest"):
            export(handoff, self.paper)
        self.assertFalse(self.paper.exists())
        # Even a new adjudication cannot silently renew the earlier author decision.
        pair = [amend(role, lambda r: r.update(checks_sha256=digest(checks)))
                for role in ("first", "second")]
        amend("third", lambda r: r.update(reviews_sha256=digest(pair)))
        with self.assertRaisesRegex(ValueError, "Evidence changed.*q3"):
            export(handoff, self.paper)
        with self.assertRaisesRegex(ValueError, "Evidence changed.*q3"):
            self.rebuild()
        self.assertFalse(self.paper.exists())
        before = read(self.ledger / "questions.json")
        original = before["papers"]["P001"]["cards"]
        old = {k: v["evidence_sha256"] for k, v in original.items()}
        bind(before, self.ledger / "claims.json")
        self.assertEqual([k for k, v in original.items() if old[k] != v["evidence_sha256"]], ["q3"])

    def test_reassigning_items_invalidates_export(self):
        shutil.copytree(self.root / "Papers/P001", self.paper)
        mapping = next(iter(self.links.values()))["review"]["items"]
        mapping["q2"], mapping["q3"] = mapping["q3"], mapping["q2"]
        with self.assertRaisesRegex(ValueError, "mapping changed"):
            self.rebuild()
        self.assertFalse((self.out / "index.html").exists())

    def test_withdrawn_label_and_qualification_hide_linked_explanations(self):
        self.copy_ledger()
        entry = next(iter(self.links.values()))
        del entry["handoff"], entry["package_kind"]
        html = self.ledger / "author/index.html"
        store = Store(html.parent, read_contract(html.read_bytes()))
        doc = store.read()
        answers = doc["book"]["papers"]["P001"]["answers"]
        answers["q3"]["flag"] = "Please hold this back."
        answers["q4"]["issue"] = "Disagree"
        entry["review"]["revision"] = store.save(doc)["revision"]
        self.rebuild()
        for name in ("Audit/P001/index.html", "index.html"):
            text = (self.out / name).read_text("utf-8")
            self.assertNotIn("appendix caption gives", text)
            self.assertNotIn("interview mode", text.lower())
            self.assertIn("The comparison describes the respondents.", text)
        self.assertIn("Table 1", (self.out / "Audit/P001/index.html").read_text("utf-8"))

    def test_planned_open_check_reaches_author_before_grading(self):
        cards = read(self.ledger / "questions.json")["papers"]["P001"]["cards"]
        missing = [card for card in cards.values() if card["primary"] == 2]
        self.assertEqual(len(missing), 1)
        self.assertIn("interview", missing[0]["assessment"])
        self.assertTrue(missing[0]["keep"])

    def test_report_credits_and_no_private_links(self):
        page = (self.root / "Audit/P001/index.html").read_text("utf-8")
        self.assertIn(self.card["date"], page)
        self.assertIn(self.card["version"], page)
        self.assertNotIn("Internal/", page)

    def test_inventory_recognizes_markdown_and_digest_names_are_distinct(self):
        script = Path(__file__).absolute().parent
        example = self.out / "study"
        example.mkdir()
        (example / "paper.md").write_text("Fictional study.")
        result = subprocess.run([sys.executable, "-B", str(script / "01_inventory.py"),
                                 "--out", str(self.out / "inventory"), str(example)], capture_output=True)
        self.assertRegex(result.stdout + result.stderr, rb"candidates=\s*1\b")
        design = subprocess.run([sys.executable, "-B", str(script / "check_designs.py"),
                                 str(self.ledger / "trace-plan.json"), str(self.ledger / "trace.json")],
                                capture_output=True)
        out = json.loads(design.stdout)
        self.assertNotEqual(out["review_inputs"]["plan_sha256"], out["plan_sha256"])
        for key, value in out["review_inputs"].items():
            self.assertEqual(read(self.ledger / "first.json")[key], value)
