"""Fictional private package checks. Run with python -B scripts/test_package.py."""
import json
import os
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from check_package import checked_root, inspect, pairs, sha


class PackageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.pkg, self.a, self.b = [self.root / n for n in ("bundle", "a", "b")]
        self.pkg.mkdir()
        (self.pkg / "README.md").write_text("Run with Python.")
        (self.pkg / "run.py").write_text("import calc\nraise AssertionError('never run')")
        (self.pkg / "calc.py").write_text("import csv")
        self.table = "term,n,value\nA,20,0.5\n"
        for folder in (self.a, self.b):
            folder.mkdir()
            (folder / "summary.csv").write_text(self.table)
        self.output = dict(script="calc.py", claims=["C1"], exhibit="Table 1", inputs=["source.csv"])
        self.plan = dict(scope="Fictional aggregate", main_claims=["C1"], versions={"Python": "3.11"},
                         entry="run.py", scripts={"run.py": ["calc.py"], "calc.py": []},
                         inputs={"source.csv": "external"}, support=["README.md"],
                         outputs={"summary.csv": self.output})

    def check(self):
        self.report = inspect(self.plan, self.pkg, [self.a, self.b])
        return self.report["status"]

    def rules(self):
        return {item["rule"] for item in self.report["findings"]}

    def test_identical_runs_can_still_differ_from_audit(self):
        self.output["expected_sha256"] = sha(self.a / "summary.csv")
        self.assertEqual(self.check(), "runs_agree")
        for root in (self.a, self.b):
            (root / "summary.csv").write_text(self.table.replace("0.5", "0.6"))
        self.assertEqual(self.check(), "blocked")
        self.assertEqual(self.rules(), {"differs_from_audit_run_1", "differs_from_audit_run_2"})
        self.output["expected_sha256"] = "unverified"
        with self.assertRaisesRegex(ValueError, "checksum"):
            self.check()

    def test_cli(self):
        path = self.root / "plan.json"
        path.write_text(json.dumps(self.plan), encoding="utf-8")
        args = [sys.executable, "-B", Path(__file__).with_name("check_package.py"), path, self.pkg]
        pre = json.loads(subprocess.check_output(args))
        result = json.loads(subprocess.check_output(args + ["--runs", self.a, self.b]))
        self.assertEqual(pre["status"], "preflight")
        self.assertEqual(result["status"], "runs_agree")
        self.assertEqual(pre["external"], ["source.csv"])
        for key in ("sha256", "manifest_sha256"):
            self.assertEqual(result[key], pre[key])
        path.write_text("{}", encoding="utf-8")
        bad = subprocess.run(args, capture_output=True)
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(json.loads(bad.stdout)["status"], "blocked")

    def test_limits_and_leaks(self):
        (self.pkg / "source.csv").write_text("excluded")
        (self.pkg / "scratch.txt").write_text("unlisted")
        (self.pkg / "calc.py").unlink()
        self.assertEqual(self.check(), "blocked")
        self.assertEqual(self.rules(), {"missing", "unlisted", "external_in_bundle"})
        self.assertEqual(set(self.report["sha256"]), {"README.md", "run.py"})
        self.assertNotIn("excluded", json.dumps(self.report))

    def test_unsafe(self):
        (self.pkg / "run.py").write_text(
            "import other\npassword='sample-only'\n# /home/example\n# https://example.org")
        self.assertEqual(self.check(), "review")
        self.assertEqual(self.rules(), {"network", "possible_secret", "local_path", "undeclared_import"})
        self.assertNotIn("sample-only", json.dumps(self.report))

    def test_r_and_orphan(self):
        self.plan["scripts"]["spare.R"] = []
        (self.pkg / "spare.R").write_text("library(stats)\nx <- other::example()")
        self.assertEqual(self.check(), "review")
        self.assertEqual(self.rules(), {"undeclared_import", "orphan"})
        self.plan["versions"]["other"] = "1.2.0"
        self.plan["scripts"]["run.py"].append("spare.R")
        self.assertEqual(self.check(), "runs_agree")

    def test_manual_package_inventory_keeps_dependency_review_open(self):
        self.plan.update(entry="analysis.ipynb", scripts={"analysis.ipynb": []},
                         inputs={"source.csv": "bundled"})
        self.output["script"] = "analysis.ipynb"
        for name in ("calc.py", "run.py"):
            (self.pkg / name).unlink()
        (self.pkg / "README.md").write_text("Open the notebook. See https://example.org")
        (self.pkg / "analysis.ipynb").write_text('{"cells":[]}')
        (self.pkg / "source.csv").write_text("fictional\n1\n")
        self.assertEqual(self.check(), "review")
        self.assertEqual(self.rules(), {"manual_dependency_check"})
        self.assertEqual(self.report["sha256"], {p.name: sha(p) for p in self.pkg.iterdir()})
        self.assertTrue(self.report["outputs"]["summary.csv"]["byte_equal"])

    def test_shape(self):
        with self.assertRaises(ValueError):
            pairs([("x", 0), ("x", 1)])
        with self.assertRaises(ValueError):
            inspect(self.plan, self.pkg, [self.a, self.a])
        for name in ("../hidden", "/outside", "C:/outside", "ad:stream", "CON", "RUN.PY"):
            self.plan["support"] = ["README.md", name]
            with self.assertRaises(ValueError):
                self.check()
        self.plan["support"] = ["README.md"]
        self.plan["main_claims"].append("C2")
        with self.assertRaises(ValueError):
            self.check()

    def test_root_boundaries(self):
        for bad_path in (Path(r"\\example.invalid\share\project"), self.a / ".." / "bundle"):
            with self.assertRaises(ValueError):
                checked_root(bad_path)
        if os.name == "nt":
            with patch("ctypes.windll.kernel32.GetDriveTypeW", return_value=4):
                with self.assertRaisesRegex(ValueError, "local drive"):
                    self.check()
        original = Path.lstat

        def simulate_link(path):
            if path == self.root:
                return SimpleNamespace(st_mode=stat.S_IFLNK)
            if self.root in path.parents:
                self.fail("Reached the target before rejecting its ancestor")
            return original(path)

        with patch.object(Path, "lstat", simulate_link):
            for child in (self.root / "plan.json", self.pkg, self.a):
                with self.assertRaisesRegex(ValueError, "Links"):
                    checked_root(child)

    def test_simulation_inventory(self):
        candidate = runpy.run_path(str(Path(__file__).with_name("01_inventory.py")))["candidate"]
        for ext in ("nlogo", "nlogo3d", "nlogox", "nlogox3d", "nls", "java", "jar", "ps1"):
            self.assertEqual(candidate(Path("model." + ext)), "code")

    def test_link(self):
        try:
            os.link(self.a / "summary.csv", self.pkg / "side.csv")
        except OSError:
            self.skipTest("Hard links unavailable")
        with self.assertRaises(ValueError):
            self.check()

    def test_partial(self):
        (self.a / "summary.csv").unlink()
        (self.b / "summary.csv").write_text("")
        (self.b / "log.txt").write_text("diagnostics")
        self.assertEqual(self.check(), "blocked")
        self.assertEqual(self.rules(), {"absent_or_empty_run_1", "absent_or_empty_run_2", "unexpected_run_2"})

    def test_ambiguous_keys(self):
        self.output["tolerance"] = dict(keys=["term"], columns=["value"], absolute="1e-8",
                                        reason="Precision test")
        for root in (self.a, self.b):
            (root / "summary.csv").write_text(self.table + "A,6,0.6\n")
        self.assertEqual(self.check(), "blocked")
        self.assertEqual(self.rules(), {"output_mismatch"})

    def test_strict_and_relaxed(self):
        target = self.b / "summary.csv"
        target.write_text("term,n,value\nA,20,0.50001\n")
        self.assertEqual(self.check(), "blocked")
        self.output["tolerance"] = dict(keys=["term"], columns=["value"], absolute="0.00001", reason="Precision test")
        self.assertEqual(self.check(), "runs_agree")
        self.assertFalse(self.report["outputs"]["summary.csv"]["byte_equal"])
        for value in ("A,20,0.500011", "B,20,0.5", "A,21,0.5", "A,20,NaN", "A,20,0.5\nC,1,3"):
            target.write_text("term,n,value\n" + value + "\n")
            self.assertEqual(self.check(), "blocked")
            self.assertEqual(self.rules(), {"output_mismatch"})
        self.output["tolerance"]["absolute"] = "Infinity"
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
