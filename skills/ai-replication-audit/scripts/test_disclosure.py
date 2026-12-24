"""Saved author decisions apply to every occurrence before reader exports."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from author_review import build as questionnaire, prepare
from check_trace import digest, read
from dashboard import build
from demo import ASSETS
from disclosure import check_package_disclosure
from score_points import reviewed
from test_author_review import embedded, sample


class DisclosureTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.out = root / "reports"
        self.out.mkdir()
        self.plan = root / "claims.json"
        data = sample()
        paper = data["papers"]["Demo"]
        paper["doi"] = "10.0000/train"
        cards = paper["cards"]
        cards["q2"] = dict(cards["q1"], topic="Second check")
        cards["q3"] = dict(cards["q1"], topic="Third check")
        cards["q1"]["assessment"] = ("The train’s holiday trips are missing. "
                                     "The weekday “increase” covers May–June only.")
        cards["q3"]["assessment"] = "The stations used different counting procedures."
        html = questionnaire(*prepare(data), data["date"])
        (root / "author").mkdir()
        (root / "author/index.html").write_text(html, encoding="utf-8")
        item = embedded(html, "data")["Demo"]
        answers = item["seeds"]
        answers["q1"].update(issue="Disagree", vote="Agree")
        answers["q2"].update(issue="Agree", vote="Disagree")
        answers["q3"].update(issue="Agree", vote="Agree", note="Private response")
        saved = dict(version=item["key"], last="q1", answers=answers, dim=0, subject="",
                     group="subject", notes={"C1": "Private comment"})
        book = dict(version=embedded(html, "contract")["version"], paper="Demo", papers={"Demo": saved})
        plan, checks, self.card = [read(ASSETS / ("example_" + k + ".json")) for k in ("plan", "checks", "card")]
        plan["paper"] = checks["paper"] = "Demo"
        checks["plan_sha256"] = digest(plan)
        checks["checks"][0]["why"] = "Rejected finding"
        checks["checks"][2]["why"] = "Rejected correction"
        p = self.card["papers"][0]
        ledger = dict(papers=[dict(p, id="Demo", plan="plan.json", review_mode="demo")])
        for name, doc in [("plan", plan), ("checks", checks), ("claims", ledger),
                          ("author/responses", dict(revision=3, book=book))]:
            (root / (name + ".json")).write_text(json.dumps(doc), encoding="utf-8")
        self.entry = dict(id="Demo", roles="Fictional author", title=paper["title"], doi=paper["doi"],
                          report="copy.html", claims={"C1": dict(name="Travel", reasons=["One", "Two", "Three"])},
                          notes=[dict(item=k, title=k, body=v, codes=["C1"], location="Table")
                                 for k, v in [("q1", "Private finding"), ("q2", "Private edit"),
                                              ("q3", "Approved note")]],
                          review=dict(path="author/index.html", revision=3,
                                      items=dict(q1=["abstract.1"], q2=["appendix.A"], q3=["table1.a"])))
        self.links = {p["year"] + " " + p["name"]: self.entry}

    def test_disagreements_hide_both_sides_without_changing_grades(self):
        before = reviewed(self.plan)
        build(self.card, self.links, self.out, self.plan)
        evidence = (self.out / "copy.html").read_text(encoding="utf-8")
        page = (self.out / "index.html").read_text(encoding="utf-8")
        for text in (evidence, page):
            self.assertIn("The author has the final say", text)
            for word in ("Rejected", "Private finding", "Private edit", "Private comment",
                         "Private response", "7.0 percentage points", "printed locations"):
                self.assertNotIn(word, text)
        self.assertIn("Approved note", page)
        self.assertEqual(evidence.count("<article>"), 1)
        self.assertIn("Table 1, row A", evidence)
        self.assertEqual(before, reviewed(self.plan))
        self.assertIn("Rejected correction", self.plan.with_name("checks.json").read_text())

    def test_missing_review_link_cannot_fall_back_to_raw_report(self):
        del self.entry["review"]
        (self.out / "copy.html").write_text("Unfiltered evidence")
        with self.assertRaisesRegex(ValueError, "Map the saved author review"):
            build(self.card, self.links, self.out, self.plan)
        self.assertFalse((self.out / "index.html").exists())

    def test_copied_finding_in_unstructured_summary_blocks_export(self):
        self.entry["intro"] = "The label is off by one point. The trend holds."
        with self.assertRaisesRegex(ValueError, "copied wording"):
            build(self.card, self.links, self.out, self.plan)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_access_token_in_a_paper_summary_blocks_export(self):
        self.entry["intro"] = "Check the data with access_token=hidden-value."
        with self.assertRaisesRegex(ValueError, "credentials") as caught:
            build(self.card, self.links, self.out, self.plan)
        self.assertNotIn("hidden-value", str(caught.exception))
        self.assertEqual(list(self.out.iterdir()), [])

    def test_declined_proposal_and_finding_cannot_enter_reader_prose(self):
        for wording in ("Use 21%.", "The share was 21%.", "Use **21%**.", "Use 21% in the caption."):
            self.entry["intro"] = "Extra detail. " + wording
            with self.subTest(wording=wording), self.assertRaisesRegex(ValueError, "copied wording"):
                build(self.card, self.links, self.out, self.plan)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_reader_files_are_checked_including_notebook_cell_source(self):
        source = self.plan.parent / "author/index.html"
        for name, body in [("Errata.md", "Short summary. Use 21%."),
                           ("updated.R", "# The share was\n21%."),
                           ("analysis.ipynb", json.dumps({"cells": [{"source": ["Use ", "21%."]}]}))]:
            path = self.out / name
            path.write_text(body, encoding="utf8")
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "copied wording"):
                check_package_disclosure(source, "Demo", self.out)
            path.unlink()

    def test_declined_sentences_and_punctuation_block_both_exports(self):
        source = self.plan.parent / "author/index.html"
        errata = self.out / "Errata.md"
        for wording in ("The label is off by one point.", "The train’s holiday trips are missing.",
                        "The train's holiday trips are missing. The weekday “increase” covers May–June only.",
                        'The weekday "increase" covers May-June only.',
                        "The train&#39;s **holiday trips** are missing!"):
            with self.subTest(wording=wording):
                self.entry["intro"] = "Reader summary. " + wording
                with self.assertRaisesRegex(ValueError, "copied wording"):
                    build(self.card, self.links, self.out, self.plan)
                self.assertEqual(list(self.out.iterdir()), [])
                errata.write_text(self.entry["intro"], encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "copied wording"):
                    check_package_disclosure(source, "Demo", self.out)
                errata.unlink()

    def test_approved_and_unrelated_text_survive_both_checks(self):
        # “The trend holds.” also ends a declined item and is too generic by itself.
        text = ("The stations used different counting procedures. "
                "The route map contains two regions. The trend holds.")
        self.entry["intro"] = text
        path = self.out / "Errata.md"
        path.write_text(text, encoding="utf-8")
        check_package_disclosure(self.plan.parent / "author/index.html", "Demo", self.out)
        build(self.card, self.links, self.out, self.plan)
        self.assertIn(text, (self.out / "index.html").read_text(encoding="utf-8"))
        self.assertEqual(text, path.read_text(encoding="utf-8"))

    def test_errata_use_decisions_across_the_same_questionnaire(self):
        data = sample()
        data["papers"]["Other"] = sample()["papers"]["Demo"]
        other = data["papers"]["Other"]
        other.update(title="A fictional bus", doi="10.0000/bus")
        refused = "The bus survey omitted several holidays."
        other["cards"]["q1"]["assessment"] = refused + " The trend holds."
        html = questionnaire(*prepare(data), data["date"])
        book = dict(version=embedded(html, "contract")["version"], paper="Demo", papers={})
        for pid, item in embedded(html, "data").items():
            answers = item["seeds"]
            answers["q1"].update(issue="Agree", vote="Disagree" if pid == "Other" else "Agree")
            book["papers"][pid] = dict(version=item["key"], last="q1", answers=answers, dim=0,
                                       subject="", group="subject", notes={})
        source = self.plan.parent / "index.html"
        source.write_text(html, encoding="utf-8")
        source.with_name("responses.json").write_text(json.dumps(dict(revision=1, book=book)), encoding="utf-8")
        errata = self.out / "Errata.md"
        errata.write_text(refused, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "copied wording"):
            check_package_disclosure(source, "Demo", self.out)
        errata.write_text("The route names have been updated.", encoding="utf-8")
        check_package_disclosure(source, "Demo", self.out)

    def test_shared_fields_and_hidden_evidence_are_checked_before_writing(self):
        checks = self.plan.with_name("checks.json")
        record = read(checks)
        sentence = "Suburban stations were excluded from the count."
        record["checks"][0]["why"] += ". " + sentence
        checks.write_text(json.dumps(record), encoding="utf-8")
        for key, value in (("scope", sentence), ("scope", "The label is off by one point."),
                           ("author", "The train's holiday trips are missing.")):
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "copied wording"):
                build(dict(self.card, **{key: value}), self.links, self.out, self.plan)
        self.assertEqual(list(self.out.iterdir()), [])

    def test_earlier_paper_cannot_repeat_a_later_papers_declined_text(self):
        # Sorted first, before the paper carrying the author review.
        extra = dict(self.card["papers"][0], name="Another paper", year="2025")
        self.card["papers"].append(extra)
        root = self.plan.parent / "other"
        root.mkdir()
        plan = dict(read(ASSETS / "example_plan.json"), paper="Other")
        checks = dict(read(ASSETS / "example_checks.json"), paper="Other", plan_sha256=digest(plan))
        for name, value in (("plan", plan), ("checks", checks)):
            (root / (name + ".json")).write_text(json.dumps(value), encoding="utf-8")
        ledger = read(self.plan)
        ledger["papers"].append(dict(extra, id="Other", plan="other/plan.json", review_mode="demo"))
        self.plan.write_text(json.dumps(ledger), encoding="utf-8")
        self.links["2025 Another paper"] = dict(id="Other", roles="Fictional author", report="other.html",
                                                claims=self.entry["claims"], intro="The label is off by one point.")
        (self.out / "other.html").write_text("Existing reviewed report.", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "copied wording"):
            build(self.card, self.links, self.out, self.plan)
        self.assertEqual([p.name for p in self.out.iterdir()], ["other.html"])

    def test_reading_position_preserves_review_receipt_and_dashboard(self):
        from receipts import snapshot
        from review_server import Store, read_contract
        from read_review import review
        source = self.plan.parent / "author/index.html"
        store = Store(source.parent, read_contract(source.read_bytes()))
        old = snapshot(source)
        doc = store.read()
        doc["book"]["papers"]["Demo"].update(last="q2", dim=2, group="impact", impact="label")
        store.save(doc)
        self.assertEqual(snapshot(source), old)
        self.assertEqual(review(source)["revision"], 3)
        build(self.card, self.links, self.out, self.plan)
        doc = store.read()
        doc["book"]["papers"]["Demo"]["answers"]["q3"]["vote"] = "Disagree"
        store.save(doc)
        self.assertNotEqual(snapshot(source), old)
        self.assertEqual(review(source)["revision"], 5)

    def test_stale_review_or_incomplete_map_cannot_publish(self):
        spec = self.entry["review"]
        spec["revision"] -= 1
        with self.assertRaisesRegex(ValueError, "Review changed"):
            build(self.card, self.links, self.out, self.plan)
        spec["revision"] += 1
        del spec["items"]["q2"]
        with self.assertRaisesRegex(ValueError, "every author review item"):
            build(self.card, self.links, self.out, self.plan)
        self.assertEqual(list(self.out.iterdir()), [])
