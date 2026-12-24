"""Tests for unrounded grades, three-check dots and equal-weight paper summaries."""
from fractions import Fraction
from itertools import permutations, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from score_points import (DIMENSIONS, POINTS, average_grade, fraction, grade, outcome,
                          portfolio, result_grade, reviewed, score)


def paper(*triplets):
    return {"id": "Example", "claims": [
        {"code": f"R{i}", "main": True, "points": list(points)}
        for i, points in enumerate(triplets)
    ]}


def group(*papers):
    return portfolio([(p, score(p)) for p in papers])


class ScoringTests(unittest.TestCase):
    def test_scoring_checks_independent_reviews_against_blocked_design(self):
        from check_designs import assess
        from check_trace import digest
        from test_designs import case, failed
        assets = Path(__file__).resolve().parents[1] / "assets"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def save(name, data):
                (root / name).write_text(json.dumps(data), encoding="utf-8")
            for name in ("plan", "checks"):
                (root / f"{name}.json").write_bytes((assets / f"example_{name}.json").read_bytes())
            occurrence = json.loads((root / "plan.json").read_bytes())
            design, trace = failed()
            design.update(paper=occurrence["paper"], main_claims=["C1"])
            for test in design["tests"]:
                test.update(claims=["C1"], dimensions=["rigor"])
            trace["plan_sha256"] = assess(design)["plan_sha256"]
            case(trace, "window.positions.4")["status"] = "blocked"
            trace["anomalies"][0]["status"] = "blocked"
            save("trace-plan.json", design)
            claim = dict(code="C1", main=True, points=[100, 100, 90])
            p = dict(id=occurrence["paper"], plan="plan.json", claims=[claim])
            ledger = root / "claims.json"
            def run():
                save("claims.json", {"papers": [p]})
                return reviewed(ledger)[p["id"]][1]
            with self.assertRaisesRegex(ValueError, "both trace-plan"):
                run()
            save("trace.json", trace)
            with self.assertRaisesRegex(ValueError, "two independent"):
                run()
            p["reviews"] = ["a.json", "b.json"]
            checks = json.loads((root / "checks.json").read_bytes())
            def opinions(explanation):
                for name in ("a", "b"):
                    save(name + ".json", dict(paper=p["id"], plan_sha256=digest(occurrence),
                        reviewer=name, issues={}, trace_sha256=digest(trace), checks_sha256=digest(checks),
                        missing_test=explanation,
                        judgments={"C1/"+k: dict(points=v, interpretation="scope", evidence="Window")
                                   for k, v in zip(DIMENSIONS, claim["points"])}))
            opinions("None")
            with self.assertRaisesRegex(ValueError, "missing test"):
                run()
            reason = "Both windows were tested. Only the intended policy definition remains unknown."
            opinions(reason)
            with self.assertRaisesRegex(ValueError, "C1/rigor open"):
                run()
            claim["points"][2] = None
            opinions(reason)
            summary = run()
            self.assertEqual(summary["rigor"]["grade"], "Open")
            self.assertEqual(summary["reproducibility"]["grade"], "A")
            self.assertEqual(summary["overall"]["grade"], "Open")
            script = Path(__file__).resolve().with_name("reconcile_reviews.py")
            cmd = [sys.executable, "-B", script, "plan.json", *p["reviews"]]
            report = json.loads(subprocess.check_output(cmd, cwd=root))
            self.assertFalse(report["needs_third"])
            self.assertEqual(report["missing_tests"], {"a": reason, "b": reason})
            self.assertEqual(report["open_judgments"], ["C1/rigor"])
            self.assertEqual(summary["review_mode"], "full")
            p["reviews"].pop()
            self.assertRaisesRegex(ValueError, "Review incomplete", run)
            p["reviews"].append("b.json")
            (root / "b.json").unlink()
            self.assertRaisesRegex(ValueError, "Review incomplete", run)
            opinions(reason)
            p["review_mode"] = "demo"
            self.assertRaisesRegex(ValueError, "exceptions", run)
            del p["review_mode"]
            changed = checks["checks"][-1]
            changed["maintained"], changed["raw"]["maintained"] = "6.0 percentage points", "6.000"
            save("checks.json", checks)
            self.assertRaisesRegex(ValueError, "current checks.json", run)
            (root / "checks.json").write_bytes((assets / "example_checks.json").read_bytes())
            trace["starting_point"] = "A different file"
            save("trace.json", trace)
            with self.assertRaisesRegex(ValueError, "current design trace"):
                run()
            (root / "trace-plan.json").unlink()
            (root / "trace.json").unlink()
            with self.assertRaisesRegex(ValueError, "Restore the design evidence"):
                run()
            del p["reviews"]
            claim["points"] = [100, 100, 100]
            self.assertRaisesRegex(ValueError, "Review incomplete", run)
            p["review_mode"] = "legacy"
            self.assertRaisesRegex(ValueError, "Unknown review_mode", run)
            p["review_mode"] = "historical"
            summary = run()
            self.assertIn("unverified", summary["review_status"])
            self.assertEqual(summary["overall"]["grade"], "A")

    def test_cli_aggregates_and_selected_paper_check(self):
        from check_trace import digest
        assets = Path(__file__).resolve().parents[1] / "assets"
        papers = []
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for paper_id, author, points in (("P1", "solo", [60, 80, 100]), ("P2", "coauthored", [100]*3)):
                folder = root / paper_id
                folder.mkdir()
                plan = json.loads((assets / "example_plan.json").read_bytes())
                checks = json.loads((assets / "example_checks.json").read_bytes())
                plan["paper"] = checks["paper"] = paper_id
                checks["plan_sha256"] = digest(plan)
                for name, doc in (("plan", plan), ("checks", checks)):
                    (folder / (name + ".json")).write_text(json.dumps(doc), encoding="utf-8")
                papers.append(dict(id=paper_id, review_mode="demo", plan=f"{paper_id}/plan.json", authorship=author,
                                   claims=[dict(code="C1", main=True, points=points)]))
            ledger = root / "claims.json"
            ledger.write_text(json.dumps(dict(papers=papers)), encoding="utf-8")
            script = Path(__file__).resolve().with_name("score_points.py")
            output = json.loads(subprocess.check_output([sys.executable, "-B", script, ledger]))
            self.assertEqual(output["all_papers"]["overall"]["points"], 90)
            self.assertEqual(output["solo_authored"]["overall"]["points"], 80)
            self.assertEqual(output["all_papers"]["fully_replicated"]["full"], 1)
            self.assertNotIn("coauthored", output)
            self.assertEqual(set(reviewed(ledger, only="P1")), {"P1"})
            self.assertRaisesRegex(ValueError, "Unknown paper", reviewed, ledger, only="P3")

    def test_review_records_stay_separate_and_authorship_is_optional(self):
        assets = Path(__file__).resolve().parents[1] / "assets"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("plan", "checks"):
                (root / f"{name}.json").write_bytes((assets / f"example_{name}.json").read_bytes())
            plan = json.loads((root / "plan.json").read_text(encoding="utf-8"))
            p = json.loads((assets / "example_card.json").read_text(encoding="utf-8"))["papers"][0]
            p.update(id=plan["paper"], plan="plan.json", review_mode="demo")
            p.pop("authorship", None)
            ledger = root / "claims.json"

            def save():
                ledger.write_text(json.dumps({"papers": [p]}), encoding="utf-8")

            save()
            records = {}
            original = reviewed(ledger)
            self.assertEqual(reviewed(ledger, records=records), original)
            summary = original[p["id"]][1]
            self.assertNotIn("authorship", summary)
            for key in ("issues", "occurrences"):
                self.assertTrue(records[p["id"]][key])
                self.assertNotIn(key, summary)
            for authorship in ("solo", "coauthored"):
                p["authorship"] = authorship
                save()
                self.assertEqual(reviewed(ledger)[p["id"]][1], dict(summary, authorship=authorship))
            p["authorship"] = "unknown"
            save()
            records.clear()
            with self.assertRaisesRegex(ValueError, "authorship"):
                reviewed(ledger, records=records)
            self.assertFalse(records)

    def test_all_three_check_combinations(self):
        bands = ((94, "A"), (89, "A−"), (79, "B"), (69, "C"), (59, "D"), (0, "F"))
        for row in product((*POINTS, None), repeat=3):
            mark = ("failed" if 0 in row else "open" if None in row
                    else "full" if all(x >= 80 for x in row) else "partial")
            letter = "Open" if None in row else next(g for limit, g in bands if sum(row) >= 3 * limit)
            self.assertEqual((outcome(row), result_grade(row)), (mark, letter), row)

    def test_unrounded_grades(self):
        self.assertEqual(grade(None), "Open")
        self.assertEqual((grade(0), grade(100)), ("F", "A"))
        self.assertEqual(average_grade(None), "Open")
        self.assertEqual((average_grade(0), average_grade(100)), ("F", "A"))
        for boundary, below, at in ((60, "F", "D"), (70, "D", "C"), (80, "C", "B"),
                                    (90, "B", "A−"), (95, "A−", "A")):
            self.assertEqual(grade(boundary), at)
            self.assertEqual(grade(boundary - Fraction(1, 10**20)), below)
            self.assertEqual(average_grade(boundary - 1), at)
            self.assertEqual(average_grade(boundary - 1 - Fraction(1, 10**20)), below)
            self.assertEqual(grade(boundary - 1), below)
        for value in (-1, 101, True):
            for convert in (grade, average_grade):
                with self.assertRaises(ValueError):
                    convert(value)

    def test_admissible_check_points_and_legacy_record_protection(self):
        self.assertEqual(POINTS, (0, 40, 60, 70, 80, 90, 95, 100))
        for value, expected in zip(POINTS, ["F", "F", "D", "C", "B", "A−", "A", "A"]):
            self.assertEqual(score(paper([value] * 3))["rigor"]["claim_grades"], [expected])
        for old in (65, 75):
            record = paper([90, 80, old])
            before = json.dumps(record)
            with self.assertRaisesRegex(ValueError, "earlier scale.*scoring.md"):
                score(record)
            self.assertEqual(json.dumps(record), before)
        # Old point values can occur as legitimate means on the current scale.
        for rows, mean, letter in [((60, 70), 65, "D"), ((70, 80), 75, "C")]:
            overall = score(paper(*([v] * 3 for v in rows)))["overall"]
            self.assertEqual((overall["points"], overall["grade"]), (mean, letter))
        for fn in (outcome, result_grade):
            for invalid in (65, 75, 85, True, "70"):
                with self.assertRaises(ValueError):
                    fn([0, None, invalid])

    def test_allowance_changes_only_the_letter(self):
        first = paper([80, 80, 80], [80, 80, 95], [80, 80, 80], [80, 80, 80], [80, 80, 60])
        before = json.dumps(first)
        report = score(first)
        rigor = report["rigor"]
        self.assertEqual(rigor["claim_grades"], ["B", "A", "B", "B", "D"])
        self.assertEqual((rigor["points"], rigor["strict_grade"], rigor["grade"]), (79, "C", "B"))
        self.assertTrue(rigor["allowance"])
        self.assertEqual(report["fully_replicated"]["full"], 4)
        self.assertEqual(report["overall"]["points"], float(Fraction(239, 3)))
        self.assertEqual(report["overall"]["grade"], "B")
        second = paper([80, 80, 70], [80, 80, 80])
        combined = group(first, second)
        self.assertEqual(combined["rigor"]["points"], 77)
        self.assertEqual(combined["rigor"]["grade"], "C")
        self.assertFalse(combined["rigor"]["allowance"])
        self.assertEqual(json.dumps(first), before)

    def test_open_claim_grades_and_provisional_means(self):
        result = score(paper([70, None, 90], [95, 100, 80]))
        self.assertEqual(result["reproducibility"]["claim_grades"], ["C", "A"])
        self.assertEqual(result["overall"]["claim_grades"], ["Open", "A−"])
        self.assertEqual(result["fully_replicated"]["possible_full"], [1, 1])
        self.assertEqual(result["robustness"]["points"], 100)
        for key in ("robustness", "overall"):
            self.assertEqual(result[key]["grade"], "Open")
            self.assertEqual(result[key]["strict_grade"], "Open")
            self.assertFalse(result[key]["allowance"])
            self.assertTrue(result[key]["provisional"])

    def test_average_cannot_replace_the_weakest_check(self):
        for values, letter, dot in (
            ((80, 80, 80), "B", "full"),
            ((90, 90, 90), "A−", "full"),
            ((90, 95, 100), "A", "full"),
            ((95, 80, 70), "B", "partial"),
            ((70, 70, 70), "C", "partial"),
            ((70, None, 90), "Open", "open"),
            ((100, 100, 60), "B", "partial"),
            ((90, 80, 60), "C", "partial"),
            ((100, 100, 0), "D", "failed"),
            ((100, None, 0), "Open", "failed"),
            ((100, None, 60), "Open", "open"),
        ):
            for order in permutations(values):
                with self.subTest(points=order):
                    self.assertEqual(result_grade(order), letter)
                    self.assertEqual(outcome(order), dot)
                    summary = score(paper(order))
                    self.assertEqual(summary["overall"]["grade"], letter)
                    self.assertEqual(summary["fully_replicated"][dot], 1)

    def test_legacy_marks_validate_the_old_record_only(self):
        p = paper([80, 90, 80], [100, 60, 100], [None, 100, 0], [0, 90, 90])
        expected = score(p)
        for claim, old in zip(p["claims"], "NYOF"):
            claim["marks"] = [old]
        self.assertEqual(score(p), expected)
        self.assertEqual(expected["fully_replicated"], {
            "main": 4, "full": 1, "partial": 1, "failed": 2, "open": 0, "possible_full": [1, 1]})
        for invalid in (["Y"], ["N", "N"], [], "N", None):
            p["claims"][0]["marks"] = invalid
            with self.assertRaisesRegex(ValueError, "mark"):
                score(p)

    def test_validation_and_supporting_results(self):
        for invalid in ([80, 80], [80, 80, True], [80, 85, 80], ["80", 80, 80]):
            with self.assertRaises(ValueError):
                score(paper(invalid))
        p = paper([80] * 3)
        before = group(p)
        p["claims"].append({"code": "extra", "main": False, "points": [0] * 3})
        self.assertEqual(group(p), before)
        p["claims"][0]["main"] = False
        with self.assertRaises(ValueError):
            score(p)
        p["claims"][0]["main"] = True
        p["claims"][1]["code"] = p["claims"][0]["code"]
        with self.assertRaises(ValueError):
            score(p)
        with self.assertRaises(ValueError):
            portfolio([])

    def test_distinct_unresolved_checks_results_and_possible_passes(self):
        p = paper([100, 80, 80], [None, 80, None], [80, 60, None], [0, None, 80])
        summary = group(p)
        counts = summary["fully_replicated"]
        self.assertEqual(counts, {"main": 4, "full": 1, "open": 2, "partial": 0,
                                  "failed": 1, "possible_full": [1, 2]})
        self.assertEqual(fraction(counts), "1–2/4")
        self.assertEqual(summary["pending"], 4)
        self.assertIn("1 of 4 results fully replicated", summary["title"])
        self.assertIn("4 checks open", summary["title"])
        self.assertEqual(summary["overall"]["assessed"], 8)
        self.assertEqual(summary["overall"]["total"], 12)
        self.assertEqual(summary["overall"]["grade"], "Open")
        never_full = score(paper([60, 80, None]))["fully_replicated"]
        self.assertEqual(fraction(never_full), "0/1")

    def test_fully_blocked(self):
        summary = group(paper([None] * 3))
        self.assertEqual(summary["title"], "Awaiting evidence")
        self.assertEqual(fraction(summary["fully_replicated"]), "0–1/1")
        for key in (*DIMENSIONS, "overall"):
            self.assertEqual(summary[key]["grade"], "Open")
            self.assertIsNone(summary[key]["points"])
            self.assertEqual((summary[key]["low"], summary[key]["high"]), (0, 100))

    def test_grade_averages_papers_while_counts_pool_results(self):
        summary = group(paper([100] * 3), paper(*([[60] * 3] * 3)))
        self.assertEqual(summary["title"], "1 of 4 results fully replicated across 2 papers")
        for key in (*DIMENSIONS, "overall"):
            self.assertEqual(summary[key]["points"], 80)
            self.assertEqual(summary[key]["grade"], "B")
        exact = group(paper([100] * 3), paper([90] * 3, [90] * 3, [100] * 3),
                      paper([40] * 3, [0] * 3, [100] * 3))
        self.assertEqual(exact["overall"]["points"], 80)
        self.assertEqual(exact["overall"]["grade"], "B")
        just_below = group(paper(*([[80] * 3] * 30), [60] * 3), paper([80] * 3))
        self.assertEqual(round(just_below["overall"]["points"]), 80)
        self.assertEqual(just_below["overall"]["grade"], "B")
        self.assertEqual(just_below["overall"]["strict_grade"], "C")
        self.assertTrue(just_below["overall"]["allowance"])

    def test_bounds_apply_equal_weight_per_paper(self):
        summary = group(paper([100] * 3), paper([80] * 3, [80, 80, None]))
        self.assertEqual(summary["rigor"]["grade"], "Open")
        self.assertEqual((summary["rigor"]["low"], summary["rigor"]["high"]), (70, 95))
        self.assertEqual(summary["robustness"]["grade"], "A−")
        self.assertAlmostEqual(summary["low"], 250 / 3)
        self.assertAlmostEqual(summary["high"], 275 / 3)
        self.assertEqual(summary["pending"], 1)
        self.assertIn("1 check open", summary["title"])


if __name__ == "__main__":
    unittest.main()
