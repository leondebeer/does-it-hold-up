"""Fictional examples for the offline citation lookup."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lookup_claim import lookup


class CitationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.index = Path(tmp.name) / "doi-index.json"
        self.paper = self.index.parent / "Audit/P001/claims.json"
        self.paper.parent.mkdir(parents=True)
        self.key = "10.0000/example"
        self.title = "Fictional demonstration"
        self.entry = {"title": self.title, "claims": "Audit/P001/claims.json"}
        self.claim = {"id": "P001-C1", "claim": "Some outcome", "supported_use": "A comparison",
                      "limits": "One setting", "locations": ["Table 1"]}
        self.record = {"doi": self.key, "title": self.title, "claims": [self.claim]}
        self.save()

    def save(self):
        self.index.write_text(json.dumps({"papers": {self.key: self.entry}}), encoding="utf-8")
        self.paper.write_text(json.dumps(self.record), encoding="utf-8")

    def test_doi_and_claim_forms(self):
        for value in (self.key, "doi: " + self.key, "https://doi.org/" + self.key.upper()):
            for claim in (None, "c1", "P001-C1"):
                self.assertEqual(lookup(self.index, value, claim)["claims"], [self.claim])

    def test_earlier_paper_path_still_resolves(self):
        self.entry["claims"] = "Papers/P001/claims.json"
        self.paper = self.index.parent / self.entry["claims"]
        self.paper.parent.mkdir(parents=True)
        self.save()
        self.assertEqual(lookup(self.index, self.key)["claims"], [self.claim])

    def test_no_inference_when_missing_or_wrong(self):
        for doi, claim in (("10.0000/absent", None), (self.key, "C2"), (self.key, "P002-C1")):
            with self.assertRaises(ValueError):
                lookup(self.index, doi, claim)
        self.record["doi"] = "10.0000/different"
        self.save()
        with self.assertRaises(ValueError):
            lookup(self.index, self.key)

    def test_guard_files_and_qualifications(self):
        self.entry["claims"] = "../elsewhere.json"
        self.save()
        with self.assertRaises(ValueError):
            lookup(self.index, self.key)
        self.entry["claims"] = "Audit/P001/claims.json"
        self.claim.pop("limits")
        self.save()
        with self.assertRaises(ValueError):
            lookup(self.index, self.key)


if __name__ == "__main__":
    unittest.main()
