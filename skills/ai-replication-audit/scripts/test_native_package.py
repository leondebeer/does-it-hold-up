"""Exercise the file handoff with fictional inputs only."""
from pathlib import Path
import os
import tempfile
import unittest

from check_package import sha
from native_package import write_native


class NativePackageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dest = self.root / "Updated replication"
        self.src = self.root / "input"
        self.src.mkdir()
        (self.src / "run.md").write_bytes(b"# Run this study\nSee https://example.org\n")
        (self.src / "A & B.R").write_bytes(b"# pr\xe9cis\r\nx <- sum(y)\r\n")
        (self.src / "A & B updated.R").write_bytes(b"x <- mean(y) # Correction. Take the mean.\n")
        self.pair = {"original": "A & B.R", "updated": "A & B updated.R",
                     "marker": "Correction. Take the mean."}

    def export(self, *scripts, **kwargs):
        spec = {"readme": "run.md", "scripts": list(scripts), **kwargs}
        write_native(spec, self.src, self.dest)

    def test_exact_files(self):
        (self.src / "responses.csv").write_bytes(b"private\n")
        (self.src / "check.py").write_bytes(b"raise Exception()")
        (self.src / "sub").mkdir()
        (self.src / "sub/plot.R").write_bytes(b"plot(y)\n")
        self.export(self.pair, {"original": "sub/plot.R"})
        names = {p.relative_to(self.dest).as_posix() for p in self.dest.rglob("*") if p.is_file()}
        self.assertEqual(names, {"README.md", "A & B.R", "A & B updated.R", "sub/plot.R"})
        for name in names:
            source = self.src / ("run.md" if name == "README.md" else name)
            self.assertEqual((self.dest / name).read_bytes(), source.read_bytes())
        with self.assertRaises(FileExistsError):
            self.export(self.pair)
        self.assertTrue((self.dest / "sub/plot.R").is_file())

    def test_folder_must_match_declared_kind(self):
        with self.assertRaisesRegex(ValueError, "folder name"):
            self.export(self.pair, kind="original")
        self.assertFalse(self.dest.exists())
        self.dest = self.root / "Replication"
        self.export(self.pair, kind="original")
        self.assertEqual((self.dest / "README.md").read_bytes(), (self.src / "run.md").read_bytes())

    def test_replacement_does_not_read_original(self):
        (self.src / "table.do").write_bytes(b"* Correction after model 1\nsummarize x\n")
        self.export({"replaces": "restricted.do", "updated": "table.do",
                     "marker": "* Correction after model 1"})
        self.assertEqual({p.name for p in self.dest.iterdir()}, {"README.md", "table.do"})

    def test_restricted_original_cannot_also_be_listed_for_copy(self):
        with self.assertRaises(ValueError):
            self.export({"original": "A & B.R"}, {"replaces": "A & B.R",
                        "updated": self.pair["updated"], "marker": self.pair["marker"]})
        self.assertFalse(self.dest.exists())

    def test_author_request_needs_no_contact_link_or_original(self):
        reason = "The historical file is available upon request, subject to permission."
        (self.src / "run.md").write_text(reason, encoding="utf8")
        # Even an unreadable original alongside the addition must stay out of the export.
        (self.src / "model.R").write_bytes(b"\x00")
        self.export({"replaces": "model.R", "updated": self.pair["updated"],
                     "marker": self.pair["marker"]})
        self.assertEqual({p.name for p in self.dest.iterdir()}, {"README.md", self.pair["updated"]})
        self.assertEqual((self.dest / "README.md").read_text(encoding="utf8"), reason)

    def test_blocked_requires_documented_limit(self):
        with self.assertRaises(ValueError):
            self.export()
        with self.assertRaises(ValueError):
            self.export(blocked="Not documented")
        reason = "Access requires permission from the data provider."
        (self.src / "run.md").write_text(reason, encoding="utf8")
        self.export(blocked=reason)
        self.assertEqual((self.dest / "README.md").read_text(), reason)

    def test_manual_files_copy_only_approved_contents(self):
        (self.src / "fit.ipynb").write_bytes(b'{"cells": [], "metadata": {}}')
        (self.src / "public.bin").write_bytes(b"\x00\x01\x02")
        (self.src / "private.csv").write_bytes(b"restricted\n")
        files = [dict(path=name, role=role, approved=True, reviewed_by="Fictional reviewer",
                      permitted=True, sha256=sha(self.src / name))
                 for name, role in (("fit.ipynb", "original"), ("public.bin", "input"))]
        self.export(manual=files)
        self.assertEqual({p.name for p in self.dest.iterdir()}, {"README.md", "fit.ipynb", "public.bin"})
        for row in files:
            self.assertEqual(sha(self.dest / row["path"]), row["sha256"])

    def test_manual_files_need_explicit_review_and_matching_checksum(self):
        path = self.src / "model.ipynb"
        path.write_bytes(b'{"cells": []}')
        record = dict(path=path.name, role="original", approved=True, permitted=True,
                      reviewed_by="Fictional reviewer", sha256=sha(path))
        for changes in (dict(approved=False), dict(permitted=False), dict(reviewed_by=""),
                        dict(role="support"), dict(sha256="00"*32), dict(path="../model.ipynb"),
                        dict(path=".hidden"), dict(path="credentials.json"), dict(path="client.pem"),
                        dict(path="A & B.R"), dict(path="README.md")):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.export(self.pair, manual=[dict(record, **changes)])
            self.assertFalse(self.dest.exists())
        with self.assertRaises(ValueError):
            self.export(manual=[record, record])
        path.write_bytes(b'{"cells": ["password = 123"]}')
        with self.assertRaisesRegex(ValueError, "credentials"):
            self.export(manual=[dict(record, sha256=sha(path))])
        path.write_bytes(b'{"cells": ["revised"]}')
        with self.assertRaisesRegex(ValueError, "changed"):
            self.export(manual=[record])
        with self.assertRaisesRegex(ValueError, "cells"):
            self.export(manual=[dict(record, sha256=sha(path))])
        config = self.src / "config.ini"
        config.write_text("token = do-not-copy")
        with self.assertRaisesRegex(ValueError, "credentials"):
            self.export(self.pair, manual=[dict(record, path=config.name, role="support", sha256=sha(config))])
        self.assertFalse(self.dest.exists())

    def test_reject_before_write(self):
        (self.src / "helper.py").write_bytes(b"# Correction. Take the mean.\n")
        (self.src / "secret.R").write_bytes(b"password = 'fictional'\n")
        (self.src / "records.csv").write_bytes(b"private\n")
        (self.src / "binary.R").write_bytes(b"bad\0")
        (self.src / "local.R").write_bytes(b"x <- '/home/user/data'\n")
        for item in [
            {"original": "records.csv"}, {"original": "binary.R"}, {"original": "local.R"},
            {"original": "../outside.R"}, {"original": "C:/outside.R"}, {"original": "secret.R"},
            {"original": "A & B.R", "updated": "A & B updated.R"}, {"replaces": "A & B.R"},
            dict(self.pair, updated="helper.py"), dict(self.pair, marker="x <- mean(y)"),
            dict(self.pair, updated="a & B.r"), dict(self.pair, marker=""),
        ]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.export(item)
            self.assertFalse(self.dest.exists())
        with self.assertRaises(ValueError):
            self.export(self.pair, self.pair)
        self.assertFalse(self.dest.exists())

    def test_no_hardlinks(self):
        try:
            os.link(self.src / "A & B.R", self.src / "alias.R")
        except OSError:
            self.skipTest("Hard links unavailable")
        with self.assertRaises(ValueError):
            self.export(self.pair)
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
