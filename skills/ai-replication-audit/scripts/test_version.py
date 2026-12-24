"""Every current distribution entry point must name the same version."""
import json
from pathlib import Path
import unittest


class VersionTests(unittest.TestCase):
    def test_bundle(self):
        folder = Path(__file__).resolve().parents[1]
        expected = (folder / "VERSION").read_text(encoding="utf-8").strip()
        self.assertTrue(expected)
        for filename in ("designs.json", "example_card.json"):
            data = json.loads((folder / "assets" / filename).read_text(encoding="utf-8"))
            self.assertEqual(data["version"], expected, filename)
        checkout = folder.parents[1]
        if (checkout / "INSTALL_FOR_AI.md").is_file():
            self.assertEqual((checkout / "VERSION").read_text(encoding="utf-8").strip(), expected)
            for name in ("marketplace", "plugin"):
                source = checkout / ".claude-plugin" / (name + ".json")
                data = json.loads(source.read_text(encoding="utf-8"))
                self.assertEqual(data.get("metadata", data)["version"], expected)
