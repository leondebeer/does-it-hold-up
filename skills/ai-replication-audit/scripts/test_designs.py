"""Fictional examples. Run with python -B scripts/test_designs.py."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check_designs import CATALOG, adjacent_design, assess, digest, expand


def publisher_test():
    return dict(id="publishers", claims=["claim"], input="Training and test documents",
                rule="The test set contains only unseen publishers.",
                designs=["custom"], dimensions=["robustness", "rigor"],
                custom=dict(threat="Memorized publisher identifiers inflate test accuracy.",
                            independent="Hold out whole publishers and count correct labels by hand.",
                            benchmark="Predict for known publisher 1 and unseen publisher 2.",
                            expected=[1, 0],
                            decision="If accuracy falls to chance, limit the claim to familiar publishers."))


def publisher_example(leak):
    plan, trace = example()
    plan["tests"].append(publisher_test())
    trace["plan_sha256"] = assess(plan)["plan_sha256"]
    # Two documents from each publisher. Train the lookup on one from every
    # publisher, or hold back both documents from half the publishers.
    documents = [(p, copy, p % 2) for p in range(20) for copy in range(2)]
    train = {(p, i) for p, i, _ in documents if (i == 0 if leak else p < 10)}
    known = {p: y for p, i, y in documents if (p, i) in train}
    correct = sum(known.get(p, 0) == y for p, i, y in documents if (p, i) not in train)
    row = dict(id="publishers", case="custom.challenge", status="verified", evidence="Toy lookup",
               independent="Five withheld even-numbered publishers contribute two correct zeros each.",
               finding="Accuracy on unseen publishers is 10 out of 20.", pair=[correct, 10])
    if leak:
        row.update(status="explained", issue="leak", effect="Perfect accuracy requires familiar publishers.")
        trace["anomalies"].append(dict(id="leak", test="publishers", status="resolved",
                                       signal="Training and test publishers overlap.",
                                       resolution="Hold out entire publishers.", evidence="Split by ID"))
    predictions = [{1: 1}.get(p, 0) for p in (1, 2)]
    trace["checks"].extend([row, dict(id="publishers", case="custom.benchmark", status="verified",
                                      evidence="Toy training contains publisher 1 only.",
                                      independent="The lookup defaults to zero for unknown publishers.",
                                      finding="Only the first publisher is recognized.",
                                      pair=[predictions, [1, 0]])])
    return plan, trace


def example():
    plan = dict(paper="Fiction", version="1", revision=1, date="2026-10-01",
                main_claims=["claim"],
                tests=[dict(id="period", claims=["claim"], input="annual flags",
                            rule="Flag any event within the period",
                            designs=["core", "window"], widths=[4], any_event=True),
                       dict(id="groups", claims=["claim"], input="group fits",
                            rule="First minus second", designs=["contrast"], difference=True)])
    record = assess(plan)
    pairs = {"core.sample": 121, "core.definition": "count", "core.precision": 2.1,
             "window.positions.4": [0, 1, 1, 1, 1, 0, 0], "window.gaps": [0, 1],
             "contrast.direct": [3, 2], "contrast.power": 5.6}
    checks = []
    for key, cases in record["required"].items():
        for case in cases:
            expected = pairs[case]
            row = dict(id=key, case=case, status="verified", finding="Agreement",
                       independent="Second calculation", evidence="test log",
                       pair=[deepcopy(expected), deepcopy(expected)])
            if case == "contrast.direct":
                row.update(estimates=[11, 8], vcov=[4, 2, 4])
            checks.append(row)
    trace = dict(plan_sha256=record["plan_sha256"], checks=checks, attempts=[], anomalies=[],
                 starting_point="Fictional flags and fitted coefficients",
                 favorable_review="Hand checked group covariance",
                 consequential_review="One signal at every eligible time")
    return plan, trace


def case(trace, name):
    return next(r for r in trace["checks"] if r["case"] == name)


def failed():
    plan, trace = example()
    c = case(trace, "window.positions.4")
    c.update(status="open", issue="signal", finding="Earliest signal dropped",
             follow_up="Identify period convention")
    c["pair"][0][1] = 0
    trace["anomalies"].append(dict(id="signal", test="period", signal=c["finding"],
                                   status="open", resolution=c["follow_up"]))
    trace["attempts"].append(dict(issue="signal", date=plan["date"], cause="Path moved",
                                  change="Set working directory", result="failed", evidence="log"))
    return plan, trace


def resumed():
    prior = failed()
    plan, trace = deepcopy(prior)
    plan.update(revision=2, reason="Source recovered", previous_sha256=assess(*prior)["trace_sha256"])
    trace.update(plan_sha256=assess(plan, previous=prior)["plan_sha256"])
    case(trace, "window.positions.4").update(status="repaired", paired="both tables",
                                           effect="One eligible period restored")
    trace["anomalies"][0].update(status="resolved", resolution="Corrected index", evidence="both fits",
                                 manual_review="Independently rebuilt the event window")
    return plan, trace, prior


class DesignTests(unittest.TestCase):
    def test_catalog(self):
        plan, _ = example()
        for tag in set(CATALOG["rules"]) - {"core"}:
            if tag == "custom":
                self.assertIn("custom.challenge", assess(publisher_example(False)[0])["required"]["publishers"])
                continue
            plan["tests"][0]["designs"] = ["core", "window"] if tag == "window" else ["core", "window", tag]
            if tag == "contrast":
                plan["tests"][0]["difference"] = False
            else:
                plan["tests"][0].pop("difference", None)
            cases = assess(plan)["required"]["period"]
            self.assertTrue(any(key.startswith(tag + ".") for key in cases))
            if tag == "iv":
                self.assertIn("regression.model", cases)
            if tag == "conjoint":
                self.assertIn("experiment.delivery", cases)

    def test_complete(self):
        plan, trace = example()
        self.assertEqual(assess(plan, trace)["status"], "covered")
        trace["checks"].pop()
        self.assertEqual(assess(plan, trace)["status"], "unfinished")

    def test_unfamiliar_design_clean_and_faulty(self):
        for leak in (True, False):
            plan, trace = publisher_example(leak)
            result = assess(plan, trace)
            self.assertEqual(result["status"], "covered")
            self.assertEqual(result["open_judgments"], [])
            self.assertEqual(len(result["changes"]), int(leak))
            self.assertEqual(case(trace, "custom.challenge")["pair"], [20 if leak else 10, 10])
        trace["checks"].pop()
        self.assertEqual(assess(plan, trace)["open_judgments"], ["claim/rigor", "claim/robustness"])

    def test_custom_test_requires_a_falsifiable_plan_and_known_case(self):
        plan, trace = publisher_example(False)
        for key in ("dimensions", "custom"):
            bad = deepcopy(plan)
            del bad["tests"][-1][key]
            with self.assertRaisesRegex(ValueError, key):
                assess(bad)
        for key in ("threat", "independent", "benchmark", "expected", "decision"):
            bad = deepcopy(plan)
            bad["tests"][-1]["custom"][key] = "Check it"
            with self.assertRaisesRegex(ValueError, "benchmark"):
                assess(bad)
        case(trace, "custom.challenge")["pair"] = ["ok", "ok"]
        self.assertRaisesRegex(ValueError, "independent custom", assess, plan, trace)
        case(trace, "custom.challenge")["pair"] = [10, 10]
        case(trace, "custom.benchmark")["pair"] = [[1, 1], [1, 1]]
        self.assertRaisesRegex(ValueError, "frozen benchmark", assess, plan, trace)

    def test_follow_up_needs_a_date_and_justification(self):
        plan, trace, prior = resumed()
        plan["tests"].append(publisher_test())
        for changes in ({"reason": " "}, {"date": "2026-09-30"}):
            self.assertRaisesRegex(ValueError, "dated reason", assess, dict(plan, **changes), None, prior)
        plan["date"] = "2026-10-02"
        trace["plan_sha256"] = assess(plan, previous=prior)["plan_sha256"]
        self.assertEqual(assess(plan, trace, prior)["open_judgments"], ["claim/rigor", "claim/robustness"])

    def test_archive_legacy_custom_record_and_require_new_benchmark_on_resumption(self):
        plan, trace = publisher_example(False)
        old_plan, old_trace = deepcopy((plan, trace))
        del old_plan["tests"][-1]["custom"]
        old_trace["checks"].pop()
        old_trace["plan_sha256"] = digest(expand(old_plan, archived=True)[0])
        with self.assertRaisesRegex(ValueError, "custom"):
            assess(old_plan, old_trace)
        plan.update(revision=2, reason="Add a known publisher benchmark", date="2026-10-02",
                    previous_sha256=digest(old_trace))
        trace["plan_sha256"] = assess(plan, previous=(old_plan, old_trace))["plan_sha256"]
        occurrences = dict(scope="main", paper="Fiction", main_claims=["claim"])
        with tempfile.TemporaryDirectory() as tmp:
            root, prior = Path(tmp), Path(tmp, "prior")
            prior.mkdir()
            for folder, design, evidence in ((root, plan, trace), (prior, old_plan, old_trace)):
                for name, data in (("trace-plan", design), ("trace", evidence), ("designs", CATALOG)):
                    (folder / (name + ".json")).write_text(json.dumps(data), encoding="utf-8")
            report = adjacent_design(root, occurrences, prior / "trace-plan.json")
            self.assertEqual(report["trace_sha256"], digest(trace))
            self.assertEqual(report["open_judgments"], [])

    def test_decisive_and_ancillary_gaps(self):
        plan, trace = failed()
        self.assertEqual(len(assess(plan, trace)["open_judgments"]), 3)
        plan["tests"][0]["dimensions"] = ["robustness", "rigor"]
        trace["plan_sha256"] = assess(plan)["plan_sha256"]
        gap = trace["anomalies"][0]
        gap.update(open_dimensions=["rigor"])
        self.assertRaisesRegex(ValueError, "Explain", assess, plan, trace)
        gap["scope_reason"] = "Both windows give identical effects, but the policy definition is uncertain."
        self.assertEqual(assess(plan, trace)["open_judgments"], ["claim/rigor"])
        gap["open_dimensions"] = ["reproducibility"]
        self.assertRaisesRegex(ValueError, "Explain", assess, plan, trace)
        gap.update(open_dimensions=[], scope_reason="The unresolved date is outside the target period.")
        result = assess(plan, trace)
        self.assertEqual(result["open_judgments"], [])
        self.assertEqual(result["status"], "unfinished")

    def test_undeclared_claim(self):
        plan, trace = example()
        plan["main_claims"].append("B")
        self.assertRaisesRegex(ValueError, "Include core", assess, plan)

    def test_digest(self):
        plan, trace = example()
        plan["tests"][0]["widths"] = [3]
        self.assertRaisesRegex(ValueError, "Changed plan", assess, plan, trace)

    def test_replayed_error(self):
        plan, trace = example()
        pair = case(trace, "window.positions.4")["pair"]
        pair[0][1] = 0
        self.assertRaisesRegex(ValueError, "Unequal", assess, plan, trace)
        pair[1][1] = 0
        self.assertRaisesRegex(ValueError, "Wrong any-event", assess, plan, trace)
        pair[1].pop()
        self.assertRaisesRegex(ValueError, "every position", assess, plan, trace)

    def test_survey(self):
        plan, trace = example()
        plan["tests"][0]["designs"].append("survey")
        trace["plan_sha256"] = assess(plan)["plan_sha256"]
        row = dict(id="period", case="survey.missing", status="verified", finding="Map",
                   pair=[[1, 2], [1, 2]], independent="Compare codes", evidence="codebook")
        trace["checks"].append(row)
        self.assertRaisesRegex(ValueError, "valid, skipped", assess, plan, trace)
        row["pair"] = [[1, None, None, 0, None], [1, None, None, None, None]]
        self.assertRaisesRegex(ValueError, "Unequal", assess, plan, trace)

    def test_unchecked_covariance(self):
        plan, trace = example()
        row = case(trace, "contrast.direct")
        row["vcov"] = [4, 0, 4]
        self.assertRaisesRegex(ValueError, "contrast or standard error", assess, plan, trace)
        row["vcov"] = [4, 5, 4]
        self.assertRaisesRegex(ValueError, "Invalid contrast covariance", assess, plan, trace)
        row["vcov"] = [4, 2, 4]
        row["pair"] = [[-3, 2], [-3, 2]]
        self.assertRaisesRegex(ValueError, "contrast or standard error", assess, plan, trace)

    def test_limit(self):
        plan, trace = failed()
        self.assertEqual(assess(plan, trace)["status"], "unfinished")
        case(trace, "window.positions.4")["status"] = "blocked"
        trace["anomalies"][0]["status"] = "blocked"
        self.assertEqual(assess(plan, trace)["status"], "limited")

    def test_repair_limit(self):
        plan, trace = failed()
        trace["attempts"] *= 3
        self.assertEqual(assess(plan, trace)["attempts"], 3)
        trace["attempts"].append(trace["attempts"][0])
        self.assertRaisesRegex(ValueError, "Too many", assess, plan, trace)

    def test_stop_after_recovery_including_resumed_runs(self):
        plan, trace, prior = resumed()
        recovered = dict(trace["attempts"][0], result="recovered")
        trace["attempts"].append(recovered)
        self.assertEqual(assess(plan, trace, prior)["attempts"], 2)
        trace["attempts"].append(recovered)
        self.assertRaisesRegex(ValueError, "after recovery", assess, plan, trace, prior)
        trace["attempts"].pop()
        further = dict(plan, revision=3, previous_sha256=digest(trace))
        changed = dict(trace, attempts=trace["attempts"] + [recovered],
                       plan_sha256=assess(further, previous=(plan, trace))["plan_sha256"])
        self.assertRaisesRegex(ValueError, "after recovery", assess, further, changed, (plan, trace))

    def test_simple_description_can_use_a_custom_check(self):
        plan, _ = example()
        plan["tests"] = [dict(id="core", claims=["claim"], input="Counts", rule="Count cases",
                              designs=["core"])]
        self.assertRaisesRegex(ValueError, "custom check", assess, plan)
        plan["tests"].append(publisher_test())
        self.assertIn("custom.benchmark", assess(plan)["required"]["publishers"])

    def test_resumption(self):
        plan, trace, prior = resumed()
        self.assertEqual(assess(plan, trace, prior)["status"], "covered")
        self.assertRaisesRegex(ValueError, "requires --previous", assess, plan, trace)
        trace["attempts"] = []
        self.assertRaisesRegex(ValueError, "Preserve attempted", assess, plan, trace, prior)

    def test_dropped_history(self):
        plan, trace, prior = resumed()
        trace["anomalies"] = []
        self.assertRaisesRegex(ValueError, "disappeared", assess, plan, trace, prior)
        plan["tests"][0]["widths"] = [5]
        self.assertRaisesRegex(ValueError, "prior check", assess, plan, trace, prior)
        prior[1]["attempts"] = []
        self.assertRaisesRegex(ValueError, "Prior trace changed", assess, plan, trace, prior)

    def test_cli(self):
        cmd = [sys.executable, "-B", str(Path(__file__).with_name("check_designs.py"))]
        with tempfile.TemporaryDirectory() as folder:
            plan, trace = example()
            p, t = Path(folder) / "p.json", Path(folder) / "t.json"
            frozen = Path(folder) / "plan.json"
            occurrence = dict(scope="main", paper=plan["paper"], main_claims=plan["main_claims"],
                              occurrences=[dict(id="O1", claims=["claim"], printed="one", location="Text")])
            frozen.write_text(json.dumps(occurrence), encoding="utf-8")
            p.write_text(json.dumps(plan), encoding="utf-8")
            t.write_text(json.dumps(trace), encoding="utf-8")
            self.assertNotIn("review_inputs", json.loads(subprocess.check_output(cmd + [str(p)])))
            missing = subprocess.run(cmd + [str(p), str(t)], capture_output=True)
            self.assertEqual(missing.returncode, 2)
            checks = dict(paper=plan["paper"], plan_sha256=digest(occurrence), checks=[])
            Path(folder, "checks.json").write_text(json.dumps(checks), encoding="utf-8")
            output = subprocess.check_output(cmd + [str(p), str(t)])
            self.assertEqual(json.loads(output)["status"], "covered")
            self.assertEqual(json.loads(output)["review_inputs"]["checks_sha256"], digest(checks))
            frozen.write_text(json.dumps(dict(occurrence, main_claims=["different"])), encoding="utf-8")
            mismatch = subprocess.run(cmd + [str(p)], capture_output=True)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn(b"main claim IDs", mismatch.stderr)
            frozen.write_text(json.dumps(occurrence), encoding="utf-8")
            t.write_text('{"x":1, "x":2}', encoding="utf-8")
            bad = subprocess.run(cmd + [str(p), str(t)], capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(b"Repeated JSON key", bad.stderr)


if __name__ == "__main__":
    unittest.main()
