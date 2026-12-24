from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from init_audit import initialize


class StarterTests(unittest.TestCase):
    def test_separate_working_folders_and_preserve_edits(self):
        with TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            root = initialize(parent)
            self.assertEqual(root, parent / "My Audit")
            self.assertTrue((root / "Internal/ledger").is_dir())
            papers = root / "Papers"
            first = papers / "P001"
            self.assertEqual({p for p in root.rglob("*") if p.is_file()}, {root / "Start here.md"})
            instructions = (root / "Start here.md").read_text(encoding="utf-8")
            self.assertIn("Replication/", instructions)
            self.assertIn("Updated replication/", instructions)
            self.assertIn("reads or indexes files, even locally", instructions)
            self.assertIn("authorized researcher", instructions)
            self.assertIn("link to the source", instructions)
            self.assertFalse(first.exists())
            self.assertTrue((root / "Internal/P001/Original replication").is_dir())
            self.assertTrue((root / "Audit/P001").is_dir())
            # A later initialization must leave reviewed exports untouched.
            first.mkdir()
            package = first / "Replication"
            package.mkdir()
            (package / "README.md").write_text("My first package", encoding="utf-8")
            note = first / "Errata.md"
            note.write_text("Fictional edit", encoding="utf-8")
            initialize(parent, 3)
            initialize(parent)
            self.assertEqual(note.read_text(encoding="utf-8"), "Fictional edit")
            self.assertEqual((package / "README.md").read_text(encoding="utf-8"), "My first package")
            self.assertFalse((first / "Updated replication").exists())
            self.assertEqual({p.name for p in papers.iterdir()}, {"P001"})
            self.assertEqual({p.name for p in (root / "Audit").iterdir()}, {"P001", "P002", "P003"})
            self.assertTrue((root / "Internal/P003/Original replication").is_dir())

    def test_invalid_destinations(self):
        with self.assertRaises(ValueError):
            initialize(Path(__file__).resolve().parents[1])
        with TemporaryDirectory() as tmp:
            parent = Path(tmp).resolve()
            with self.assertRaises(ValueError):
                initialize(parent, 0)
            conflict = parent / "My Audit"
            conflict.write_text("Fictional file", encoding="utf-8")
            with self.assertRaises(ValueError):
                initialize(parent)
            self.assertEqual(conflict.read_text(encoding="utf-8"), "Fictional file")
