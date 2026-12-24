"""Synthetic public ORCID fixtures only. No live requests."""
from contextlib import redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from orcid_works import main, NoRedirect


ID = "0000-0000-0001-2344"


def item(code=1, title="Example", rank=0):
    return {"put-code": code, "path": f"/{ID}/work/{code}", "visibility": "public",
            "type": "journal-article", "title": {"title": {"value": title}},
            "display-index": str(rank)}


def doi(value, relation="self"):
    return {"external-id-type": "doi", "external-id-value": value,
            "external-id-relationship": relation}


class PublicWorks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raw = Path(temp.name) / "saved.raw"
        self.dest = Path(temp.name) / "works.json"
        self.args = [ID, str(self.dest)]
        stub = patch("orcid_works.build_opener")
        self.opener = stub.start()
        self.addCleanup(stub.stop)
        self.record = {"path": f"/{ID}/works", "group": [{"work-summary": [item()]}]}

    def replay(self):
        self.raw.write_text(json.dumps(self.record), encoding="utf-8")
        main(self.args + ["--from-file", str(self.raw)])
        self.opener.assert_not_called()
        return json.loads(self.dest.read_text(encoding="utf-8"))

    def test_live_request(self):
        request = self.opener.return_value.open
        request.return_value = io.BytesIO(json.dumps(self.record).encode())
        main(["https://orcid.org/" + ID, str(self.dest)])
        self.assertIsInstance(self.opener.call_args.args[0], NoRedirect)
        req = request.call_args.args[0]
        self.assertEqual(req.full_url, f"https://pub.orcid.org/v3.0/{ID}/works")
        self.assertEqual(req.get_header("Accept"), "application/json")
        self.assertEqual(request.call_count, 1)
        result = json.loads(self.dest.read_text(encoding="utf-8"))
        self.assertEqual(result["mode"], "live")
        self.assertTrue(result["path_verified"])
        self.assertIsNone(result["works"][0]["doi"])
        with self.assertRaises(ValueError):
            NoRedirect().redirect_request(None)

    def test_groups_and_preferred_metadata(self):
        group = self.record["group"][0]
        group["external-ids"] = {"external-id": [doi("10.1234/ABC"), doi("10.1234/X", "part-of")]}
        best = item(2, "Preferred", 2)
        best["publication-date"] = {"year": {"value": "2020"}}
        best["external-ids"] = {"external-id": [doi("https://doi.org/10.1234/abc")]}
        group["work-summary"].append(best)
        self.record["group"].append({"work-summary": [item(3)]})
        result = self.replay()
        self.assertEqual(result["mode"], "replay")
        self.assertEqual(len(result["works"]), 2)
        self.assertEqual(result["works"][0],
                         dict(title="Preferred", year="2020", journal=None, type="journal-article",
                              doi="10.1234/abc", dois=["10.1234/abc"], put_codes=[1, 2]))

    def test_missing_path_and_ambiguous_identifier(self):
        del self.record["path"]
        self.record["group"][0]["external-ids"] = {
            "external-id": [doi("10.1234/a"), doi("10.1234/b"), doi("invalid")]}
        result = self.replay()
        self.assertFalse(result["path_verified"])
        self.assertIsNone(result["works"][0]["doi"])
        self.assertEqual(result["works"][0]["dois"], ["10.1234/a", "10.1234/b"])

    def test_ownership_visibility_and_schema(self):
        for bad in ({"group": [], "path": "/other/works"}, {}, {"group": [None]},
                    {"group": [{"work-summary": [item(), dict(item(2), path="/other/work/2")]}]},
                    {"group": [{"work-summary": [dict(item(), visibility="private")]}]}):
            with self.subTest(record=bad), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                self.record = bad
                self.replay()
            self.assertFalse(self.dest.exists())
        self.opener.assert_not_called()

    def test_validate_before_network_or_write(self):
        self.raw.write_text("unchanged", encoding="utf-8")
        for args in ([ID[:-1] + "5", str(self.dest)], [ID + "/works", str(self.dest)],
                     [ID, str(self.raw)]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(args)
        self.dest.write_text("untouched", encoding="utf-8")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            main(self.args)
        self.assertEqual(self.dest.read_text(encoding="utf-8"), "untouched")
        self.assertEqual(self.raw.read_text(encoding="utf-8"), "unchanged")
        self.opener.assert_not_called()


if __name__ == "__main__":
    unittest.main()
