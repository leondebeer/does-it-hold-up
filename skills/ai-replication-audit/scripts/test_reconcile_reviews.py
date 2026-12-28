"""Fictional private reviews, including one-sided issues and changes after review."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_designs import assess
from reconcile_reviews import DIMENSIONS, digest, reconcile
from test_designs import example


def design_for(plan):
    design, trace = example()
    design.update(paper=plan["paper"], main_claims=plan["main_claims"])
    for test in design["tests"]:
        test["claims"] = plan["main_claims"]
    trace.update(plan_sha256=assess(design)["plan_sha256"])
    return design, trace


def decision(disposition, **extra):
    return dict(disposition=disposition, reason="Contrast agrees", evidence="Table 2") | extra


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.plan = dict(paper="Example", scope="main", main_claims=["C1", "C2"],
                         occurrences=[dict(id="O1", claims=["C1", "C2"], printed="five", location="Table 1")])
        self.checks = dict(paper="Example", plan_sha256=digest(self.plan), checks=[
            dict(id="O1", status="agrees", original="five", maintained="five", evidence="Log 1", why="Rebuilt")])
        self.design, self.trace = design_for(self.plan)
        self.header = dict(paper="Example", plan_sha256=digest(self.plan))

        def review(name):
            return dict(self.header, reviewer=name, issues={}, checks_sha256=digest(self.checks),
                        trace_sha256=digest(self.trace), missing_test="The two windows cover the full period.",
                        judgments={
                f"{claim}/{dim}": dict(points=95, interpretation="intentions", evidence=name + ".log")
                for claim in self.plan["main_claims"] for dim in DIMENSIONS})

        self.a, self.b = review("A"), review("B")
        self.issue = dict(severity="Minor issue", interpretation="units", evidence="Table 1",
                          affects=["C1/reproducibility"])

    def third(self, decisions):
        return dict(self.header, reviewer="C", reviews_sha256=digest([self.a, self.b]),
                    decisions=decisions)

    def compare(self, third=None):
        return reconcile(self.plan, self.a, self.b, third, checks=self.checks,
                         design=assess(self.design, self.trace))

    def test_different_robustness_assessments_require_review_even_at_equal_points(self):
        key = "C1/robustness"
        self.a["judgments"][key].update(points=80, assessment="Sensitive")
        self.b["judgments"][key].update(points=80, assessment="Robust with qualifications")
        self.assertEqual(self.compare()["disputes"], [key])
        report = self.compare(self.third({key: decision("first")}))
        self.assertEqual(report["items"][key]["final"]["assessment"], "Sensitive")
        self.b["judgments"][key]["assessment"] = "Supported"
        with self.assertRaisesRegex(ValueError, "robustness assessment"):
            self.compare()

    def test_open_issue_blocks_affected_judgments_only(self):
        self.a["issues"]["scope"] = dict(self.issue, severity="Major issue", affects=["C2/rigor"])
        report = self.compare(self.third({"issue/scope": decision("open")}))
        self.assertEqual(report["open_judgments"], ["C2/rigor"])
        self.assertFalse(report["needs_third"])
        self.assertIsNone(report["items"]["C2/rigor"]["final"])
        self.assertEqual(report["items"]["C2/rigor"]["first"]["points"], 95)
        self.assertEqual(report["items"]["C2/rigor"]["open_issues"], ["issue/scope"])
        self.assertEqual(report["items"]["C1/rigor"]["final"]["points"], 95)
        self.b["issues"]["scope"] = dict(self.issue, affects=["C1/robustness"])
        report = self.compare(self.third({"issue/scope": decision("open")}))
        self.assertEqual(report["open_judgments"], ["C1/robustness", "C2/rigor"])
        report = self.compare(self.third({"issue/scope": decision("dismiss")}))
        self.assertEqual(report["open_judgments"], [])

    def test_only_documented_ancillary_issue_may_leave_every_check_closed(self):
        for change in (dict(affects=["C3/rigor"]), dict(affects=[]), dict(affects=[], scope_reason="None"),
                       dict(affects=[], scope_reason="Ancillary only", severity="Major issue")):
            self.a["issues"]["units"] = dict(self.issue, **change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.compare()
        self.a["issues"]["units"] = dict(self.issue, affects=[],
                                         scope_reason="The units occur only in an ancillary appendix.")
        report = self.compare(self.third({"issue/units": decision("open")}))
        self.assertEqual(report["open_judgments"], [])

    def test_changed_return_requires_both_reviews_then_new_adjudication(self):
        self.a["issues"]["units"] = self.issue
        third = self.third({"issue/units": decision("first")})
        self.checks["checks"][0]["evidence"] = "A revised calculation"
        for record in (self.a, self.b):
            self.assertRaisesRegex(ValueError, "current checks.json", self.compare, third)
            record["checks_sha256"] = digest(self.checks)
        self.assertRaisesRegex(ValueError, "Changed or reordered", self.compare, third)
        self.compare(self.third({"issue/units": decision("first")}))

    def test_agreement_preserves_both_sources_without_third(self):
        self.a["issues"]["I1"] = self.b["issues"]["I1"] = self.issue
        self.a["judgments"]["C2/rigor"]["points"] = self.b["judgments"]["C2/rigor"]["points"] = None
        report = self.compare()
        self.assertFalse(report["needs_third"])
        self.assertEqual(len(report["items"]), 7)
        row = report["items"]["C2/rigor"]
        self.assertIsNone(row["final"]["points"])
        self.assertNotEqual(row["first"]["evidence"], row["second"]["evidence"])
        with self.assertRaisesRegex(ValueError, "No disputes"):
            self.compare(self.third({}))

    def test_label_does_not_erase_a_separate_calculation_repair(self):
        key = "C1/reproducibility"
        for review in (self.a, self.b):
            review["issues"]["caption"] = dict(self.issue, severity="Labeling error", interpretation="caption")
            review["issues"]["weights"] = dict(self.issue, interpretation="wrong weights", evidence="Run log")
            review["judgments"][key].update(points=90, evidence="Corrected weights changed the estimate.")
        items = self.compare()["items"]
        self.assertEqual(items[key]["final"]["points"], 90)
        self.assertEqual(items["issue/caption"]["final"]["severity"], "Labeling error")
        self.assertEqual(items["issue/weights"]["final"]["severity"], "Minor issue")

    def test_every_difference_and_unique_concern_survives(self):
        self.a["judgments"]["C1/rigor"]["points"] = 100
        self.b["judgments"]["C2/rigor"]["interpretation"] = "behavior"
        self.a["issues"] = {"I1": self.issue, "table1.a": self.issue}
        self.b["issues"] = {"I1": dict(self.issue, severity="Major issue"), "I2": self.issue}
        decisions = {"C1/rigor": decision("first"), "C2/rigor": decision("open"),
                     "issue/I1": decision("second"), "issue/table1.a": decision("dismiss"),
                     "issue/I2": decision("revise", replacement=dict(
                         severity="Labeling error", interpretation="caption", affects=["C2/reproducibility"]))}
        pending = self.compare()
        self.assertTrue(pending["needs_third"])
        self.assertEqual(set(pending["disputes"]), decisions.keys())
        self.assertTrue(all(pending["items"][k]["decision"] is None for k in decisions))
        report = self.compare(self.third(decisions))
        self.assertFalse(report["needs_third"])
        items = report["items"]
        self.assertEqual(items["C1/rigor"]["final"]["points"], 100)
        self.assertIsNone(items["C2/rigor"]["final"])
        self.assertEqual(items["issue/I1"]["final"]["severity"], "Major issue")
        self.assertEqual(items["issue/I2"]["final"]["severity"], "Labeling error")
        self.assertEqual(items["issue/table1.a"]["first"], self.issue)
        self.assertIsNone(items["issue/table1.a"]["final"])
        self.assertEqual(items["issue/table1.a"]["decision"], decisions["issue/table1.a"])

    def test_exact_plan_and_distinct_reviewers(self):
        for change in (dict(paper="Other"), dict(plan_sha256="old"), dict(reviewer="a"),
                       dict(judgments={}), dict(judgments={**self.b["judgments"], "C3/rigor": {}})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                reconcile(self.plan, self.a, dict(self.b, **change), checks=self.checks,
                          design=assess(self.design, self.trace))
        for changes in (dict(points=False), dict(points=85), dict(evidence=""), dict(interpretation=" ")):
            self.b["judgments"]["C1/rigor"] = dict(self.a["judgments"]["C1/rigor"], **changes)
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.compare()

    def test_stale_incomplete_or_excess_decisions_are_rejected(self):
        self.a["issues"]["I1"] = self.issue
        third = self.third({"issue/I1": decision("first")})
        for change in (dict(reviewer="B"), dict(decisions={}), dict(reviews_sha256="old"),
                       dict(decisions={**third["decisions"], "C1/rigor": decision("first")})):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.compare(dict(third, **change))
        for bad in (decision("second"), decision("average"), decision("open", reason=""),
                    decision("dismiss", evidence=""), decision("first", points=80)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.compare(self.third({"issue/I1": bad}))
        self.a["issues"]["I1"]["evidence"] = "New table"
        with self.assertRaisesRegex(ValueError, "Changed"):
            self.compare(third)

    def test_prior_scale_requires_a_separate_revision(self):
        key = "C1/rigor"
        for old in (65, 75):
            self.b["judgments"][key]["points"] = old
            with self.assertRaisesRegex(ValueError, "earlier scale"):
                self.compare()
            self.b["judgments"][key]["points"] = 60
            proposed = dict(points=old, interpretation="narrow")
            with self.assertRaisesRegex(ValueError, "earlier scale"):
                self.compare(self.third({key: decision("revise", replacement=proposed)}))

    def test_replacement_requires_an_explicit_rubric_judgment(self):
        key = "C1/rigor"
        self.b["judgments"][key]["points"] = 70
        for bad in (decision("dismiss"), decision("revise"),
                    decision("revise", replacement=dict(points=85, interpretation="narrow"))):
            with self.assertRaises(ValueError):
                self.compare(self.third({key: bad}))
        new = dict(points=80, interpretation="narrow")
        report = self.compare(self.third({key: decision("revise", replacement=new)}))
        self.assertEqual(report["items"][key]["final"], new)

    def test_cli_exit_codes_and_duplicate_keys(self):
        script = Path(__file__).with_name("reconcile_reviews.py")
        with tempfile.TemporaryDirectory() as folder:
            files = [Path(folder, name + ".json") for name in ("plan", "a", "b", "third")]
            cmd = [sys.executable, "-B", script, *files[:3]]
            self.b["issues"]["I2"] = self.issue
            third = self.third({"issue/I2": decision("second")})
            for path, obj in zip(files, (self.plan, self.a, self.b, third)):
                path.write_text(json.dumps(obj), encoding="utf-8")
            for name, data in (("trace-plan", self.design), ("trace", self.trace), ("checks", self.checks)):
                Path(folder, name + ".json").write_text(json.dumps(data), encoding="utf-8")
            pending = subprocess.run(cmd, capture_output=True)
            self.assertEqual(pending.returncode, 1, pending.stderr)
            self.assertTrue(json.loads(pending.stdout)["needs_third"])
            done = subprocess.run([*cmd, "--third", files[3]], capture_output=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertFalse(json.loads(done.stdout)["needs_third"])
            files[2].write_text('{"issues": {}, "issues": {}}', encoding="utf-8")
            invalid = subprocess.run(cmd, capture_output=True)
            self.assertEqual(invalid.returncode, 2)
            self.assertIn(b"Repeated JSON key", invalid.stderr)


class LedgerTests(unittest.TestCase):
    def test_score_transfer_rechecks_disagreements_and_open_items(self):
        from score_points import reviewed
        assets = Path(__file__).resolve().parents[1] / "assets"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def save(name, doc):
                (root / name).write_text(json.dumps(doc), encoding="utf-8")
            for name in ("plan", "checks"):
                (root / f"{name}.json").write_bytes((assets / f"example_{name}.json").read_bytes())
            plan = json.loads((root / "plan.json").read_bytes())
            checks = json.loads((root / "checks.json").read_bytes())
            design, trace = design_for(plan)
            save("trace-plan.json", design)
            save("trace.json", trace)
            header = dict(paper=plan["paper"], plan_sha256=digest(plan))
            def opinion(who, rigor):
                return dict(header, reviewer=who, issues={}, trace_sha256=digest(trace), checks_sha256=digest(checks),
                            missing_test="The two window lengths cover the observed range.", judgments={
                    "C1/"+key: dict(points=value, interpretation="descriptive", evidence="Table 1")
                    for key, value in zip(DIMENSIONS, [100, 100, rigor])})
            a, b = opinion("A", 90), opinion("B", 100)
            save("a.json", a)
            save("b.json", b)
            p = dict(id=plan["paper"], plan="plan.json", reviews=["a.json", "b.json"],
                     claims=[dict(code="C1", main=True, points=[100, 100, 90])])
            def check():
                save("claims.json", {"papers": [p]})
                return reviewed(root / "claims.json")
            with self.assertRaisesRegex(ValueError, "disagreements"):
                check()
            p["reviews"].append("c.json")
            third = dict(header, reviewer="C", reviews_sha256=digest([a,b]),
                         decisions={"C1/rigor": decision("open")})
            save("c.json", third)
            with self.assertRaisesRegex(ValueError, "reconciled"):
                check()
            p["claims"][0]["points"][2] = None
            self.assertEqual(check()[p["id"]][1]["rigor"]["grade"], "Open")
            third["decisions"]["C1/rigor"] = decision("first")
            save("c.json", third)
            p["claims"][0]["points"][2] = 90
            self.assertEqual(check()[p["id"]][1]["rigor"]["points"], 90)
            b["judgments"] = a["judgments"]
            a["issues"]["new"] = dict(severity="Major issue", interpretation="scope", evidence="Figure 1",
                                       affects=["C1/robustness"])
            save("a.json", a)
            save("b.json", b)
            save("c.json", dict(header, reviewer="C", reviews_sha256=digest([a,b]),
                                decisions={"issue/new": decision("open")}))
            with self.assertRaisesRegex(ValueError, "C1/robustness"):
                check()
            p["claims"][0]["points"][1] = None
            result = check()[p["id"]][1]
            self.assertEqual(result["overall"]["grade"], "Open")
            self.assertEqual(result["fully_replicated"]["open"], 1)


if __name__ == "__main__":
    unittest.main()
