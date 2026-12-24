"""Fictional author-review fixtures, with no real paper or local responses."""
import contextlib
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from author_review import build, contract_for, dump, main, migrate, prepare


def sample():
    card = dict(claim="C1", subject="Travel", topic="Rounding", loc="Table 1",
                intro="The example counts trips.", finding="The share was 21%.", edit="Use 21%.", correction=dict(kind="text"),
                assessment="The label is off by one point. The trend holds.", impact="none",
                why="The reported percentage and the counts differ.", primary=1,
                links={"1": "The count reproduces."}, sources=["line"],
                rows=[["Trips", "Share"], [21, "21%"]])
    paper = dict(title="An imaginary train", short="Trips", journal="Example", year="2000",
                 doi="fictional", claims={"C1": {"statement": "Travel increased."}},
                 sources={"line": {"label": "Table", "quote": "20%"}}, cards={"q1": card})
    return {"papers": {"Demo": paper}, "date": "Example date"}


def embedded(html, name):
    return json.loads(re.search(fr'<script id="{name}" type="application/json">(.*?)</script>', html, re.S)[1])


class AuthorReviewTests(unittest.TestCase):
    def test_unpublished_paper_without_doi(self):
        example = sample()
        example["papers"]["Demo"]["doi"] = ""
        html = build(*prepare(example), example["date"])
        self.assertEqual(embedded(html, "data")["Demo"]["doi"], "")

    def test_prior_scores_and_decisions_stay_out(self):
        spec = sample()
        paper = spec["papers"]["Demo"]
        paper.update(marks="PRIVATE_GRADE", seeds={"q1": {"issue": "Agree"}})
        paper["claims"]["C1"]["points"] = [90, 100, 60]
        paper["cards"]["q1"]["grade"] = "PRIVATE_GRADE"
        html = build(*prepare(spec), spec["date"])
        self.assertNotIn("PRIVATE_GRADE", html)
        output = embedded(html, "data")["Demo"]
        self.assertNotIn("points", output["claims"]["C1"])
        self.assertEqual(output["seeds"]["q1"]["issue"], "")

    def test_safe_quotation_and_version_change(self):
        spec = sample()
        paper = spec["papers"]["Demo"]
        quote = "A & B · Δ < 5%\n</script><script>example</script> @@js@@"
        paper["sources"]["line"]["quote"] = quote
        html = build(*prepare(spec), spec["date"])
        self.assertNotIn(quote, html)
        self.assertEqual(embedded(html, "data")["Demo"]["sources"]["line"]["quote"], quote)
        contract = embedded(html, "contract")
        self.assertEqual(contract["papers"]["Demo"]["items"], ["q1"])
        paper["sources"]["line"]["quote"] = "Another excerpt"
        new_source = build(*prepare(spec), spec["date"])
        self.assertNotEqual(contract["version"], embedded(new_source, "contract")["version"])
        paper["sources"]["line"]["quote"] = quote
        paper["cards"]["q1"]["edit"] = "Use the exact fraction."
        changed = build(*prepare(spec), spec["date"])
        self.assertNotEqual(contract["version"], embedded(changed, "contract")["version"])

    def test_invalid_ids_and_unlinked_evidence(self):
        for key in ("../Demo", "constructor", "a/b"):
            spec = sample()
            spec["papers"][key] = spec["papers"].pop("Demo")
            with self.subTest(key=key), self.assertRaises(ValueError):
                prepare(spec)
        for field, bad in (("claim", "C3"), ("sources", ["absent"]), ("primary", True),
                           ("rows", [["One"], [1, 2]]), ("impact", "undecided")):
            spec = sample()
            spec["papers"]["Demo"]["cards"]["q1"][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                prepare(spec)

    def test_private_comparisons_use_only_embedded_pngs_with_descriptions(self):
        spec = sample()
        image = {"src": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
                        "+A8AAQUBAScY42YAAAAASUVORK5CYII=", "alt": "Trip counts before and after correction."}
        card = spec["papers"]["Demo"]["cards"]["q1"]
        without = embedded(build(*prepare(spec), spec["date"]), "contract")
        card["comparison"] = dict(title="Trips", caption="The labels changed.", images=[dict(image, hidden="OMIT")])
        with self.assertRaises(ValueError):
            prepare(spec)
        card["correction"] = dict(kind="figure", state="verified", summary="The order holds.",
                                  method="Redraw the labels.", trace="Demo output")
        html = build(*prepare(spec), spec["date"])
        self.assertNotIn("OMIT", html)
        self.assertEqual(embedded(html, "data")["Demo"]["cards"]["q1"]["comparison"]["images"], [image])
        self.assertNotEqual(embedded(html, "contract")["version"], without["version"])
        for plots in ([], [{}], [dict(image, alt=" ")], [dict(image, src="https://example.invalid/plot.png")],
                      [dict(image, src="data:image/png;base64,QUJD")], [dict(image, src="data:image/jpeg;base64,/9g=")]):
            card["comparison"]["images"] = plots
            with self.subTest(plots=plots), self.assertRaises(ValueError):
                prepare(spec)

    def test_reader_ignores_inactive_drafts_and_keeps_qualifications(self):
        from read_review import review
        spec = sample()
        html = build(*prepare(spec), spec["date"])
        contract = embedded(html, "contract")
        record = embedded(html, "data")["Demo"]
        paper = dict(version=record["key"], last="q1", answers=record["seeds"], dim=0,
                     subject="", group="subject", notes={"C1": ""})
        book = dict(version=contract["version"], paper="Demo", papers={"Demo": paper})
        reply = paper["answers"]["q1"]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.html"
            path.write_text(html, encoding="utf8")
            def read():
                path.with_name("responses.json").write_text(
                    json.dumps({"revision": 1, "book": book}), encoding="utf8")
                return review(path, include=True)["papers"]["Demo"]
            reply.update(issue="Suggest", vote="Agree", issueNote="  ")
            self.assertEqual(read()["open"], 1)
            reply["issueNote"] = "I mostly agree."
            self.assertEqual(read()["responses"][0]["assessment"]["text"], reply["issueNote"])
            self.assertEqual(read()["agreed_edits"], 0)
            reply["issue"] = "Agree"
            self.assertNotIn(reply["issueNote"], json.dumps(read()))
            self.assertEqual(read()["agreed_edits"], 1)
            reply["issue"] = "Disagree"
            state = read()
            self.assertEqual(state["answered"], 1)
            self.assertEqual(state["agreed_edits"], 0)
            self.assertEqual(state["responses"][0]["recommendation"]["answer"], "Skipped")
            reply.update(issue="Suggest", vote="", issueNote="I would qualify that.")
            self.assertEqual(read()["answered"], 1)
            self.assertEqual(read()["responses"][0]["recommendation"]["answer"], "Optional")
            reply.update(issue="Agree", vote="")
            self.assertEqual(read()["answered"], 0)
            spec["papers"]["Demo"]["cards"]["q1"].update(impact="holds", keep=True)
            html = build(*prepare(spec), spec["date"])
            path.write_text(html, encoding="utf8")
            new_contract = embedded(html, "contract")
            paper["version"] = new_contract["papers"]["Demo"]["version"]
            book["version"] = new_contract["version"]
            self.assertTrue(book["version"].startswith("audit-review-v4-"))
            reply.update(issue="Disagree", vote="Suggest", alternative="Historical wording.", note="Old note.")
            state = read()
            self.assertEqual((state["items"], state["answered"], state["open"]), (0, 0, 0))
            self.assertEqual((state["informational"], state["flags"]), (1, 0))
            row = state["responses"][0]
            self.assertFalse(row["required"] or row["complete"] or row["agreed_edit"])
            self.assertEqual(row["assessment"]["answer"], "No response needed")
            self.assertNotIn("Historical wording.", json.dumps(state))
            self.assertNotIn("Old note.", json.dumps(state))
            self.assertEqual(read()["responses"][0]["recommendation"]["answer"], "No change proposed")
            self.assertEqual(embedded(html, "data")["Demo"]["cards"]["q1"]["edit"], "")
            reply["flag"] = "  "
            self.assertEqual(read()["flags"], 0)
            reply["flag"] = "  Check the denominator. "
            state = read()
            self.assertEqual((state["flags"], state["items"], state["answered"], state["open"]), (1, 0, 0, 0))
            self.assertEqual(state["responses"][0]["flag"], reply["flag"])
            self.assertNotIn("denominator", json.dumps(review(path)))
            # A historical v3 file should retain its original completion rules.
            del reply["flag"]
            book["version"] = book["version"].replace("audit-review-v4-", "audit-review-v3-")
            path.write_text(html.replace(new_contract["version"], book["version"]), encoding="utf8")
            self.assertEqual(read()["answered"], 1)
            self.assertEqual(read()["responses"][0]["assessment"]["answer"], "Disagree")

    def test_mixed_review_counts_only_decisions_and_informational_flags(self):
        from read_review import review
        spec = sample()
        cards = spec["papers"]["Demo"]["cards"]
        cards["q2"] = dict(cards["q1"], impact="holds")
        cards["q3"] = dict(cards["q1"], keep=True)
        html = build(*prepare(spec), spec["date"])
        record = embedded(html, "data")["Demo"]
        replies = record["seeds"]
        replies["q1"].update(issue="Agree", vote="Agree", flag="Inactive issue flag")
        replies["q2"].update(issue="Agree", vote="Agree", flag="Please check the data source.")
        paper = dict(version=record["key"], last="q2", answers=replies, dim=0, subject="", group="subject", notes={})
        book = dict(version=embedded(html, "contract")["version"], paper="Demo", papers={"Demo": paper})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.html"
            path.write_text(html, encoding="utf8")
            path.with_name("responses.json").write_text(json.dumps({"revision": 1, "book": book}), encoding="utf8")
            counts = review(path, include=True)["papers"]["Demo"]
            rows = counts.pop("responses")
            self.assertEqual(counts, dict(items=2, answered=1, open=1, agreed_edits=1, informational=1, flags=1))
            self.assertEqual([r["required"] for r in rows], [True, False, True])
            self.assertEqual([r["complete"] for r in rows], [True, False, False])
            self.assertNotIn("Inactive issue flag", json.dumps(rows))

    def test_only_verified_labels_can_be_automatic(self):
        spec = sample()
        cards = spec["papers"]["Demo"]["cards"]
        cards["q2"] = dict(cards["q1"], impact="label", autoLog=True)
        cards["q3"] = dict(cards["q1"], impact="holds", keep=True)
        cards["q4"] = dict(cards["q1"], impact="substantial")
        html = build(*prepare(spec), spec["date"])
        items = embedded(html, "data")["Demo"]["cards"]
        self.assertEqual([(c["impact"],c["autoLog"]) for c in items.values()],
                         [("none",False), ("label",True), ("holds",False), ("substantial",False)])
        for legacy in ("No substantive impact", "Substantive issue", "Limited impact", "Minimal impact"):
            self.assertNotIn(legacy,html)
        for bad in (dict(impact="limited"),dict(impact="holds",autoLog=True,keep=True),
                    dict(impact="none",autoLog=True),dict(impact="negligible",autoLog=True),
                    dict(impact="minor",autoLog=True),
                    dict(impact="substantial",autoLog=True),dict(impact="none",autoLog="false")):
            cards["q2"] = dict(cards["q1"], **bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                prepare(spec)

    def test_labels_can_include_rounding_but_never_require_a_vote(self):
        spec = sample()
        card = spec["papers"]["Demo"]["cards"]["q1"]
        card.update(impact="label")
        html = build(*prepare(spec), spec["date"])
        x = embedded(html, "data")["Demo"]["cards"]["q1"]
        self.assertTrue(x["autoLog"])
        self.assertEqual(x["impact"], "label")
        for invalid in (dict(autoLog=False), dict(keep=True), dict(correction=dict(kind="analysis", state="pending",
                         summary="Missing", trace="Demo"))):
            spec["papers"]["Demo"]["cards"]["q1"] = dict(card, **invalid)
            with self.assertRaises(ValueError):
                prepare(spec)

    def test_negligible_becomes_a_manual_decision_until_verified(self):
        spec = sample()
        card = spec["papers"]["Demo"]["cards"]["q1"]
        card["impact"] = "negligible"
        papers, images = prepare(spec)
        prepared = papers["Demo"]["cards"]["q1"]
        self.assertFalse(prepared["keep"])
        self.assertFalse(prepared["autoLog"])
        self.assertEqual(prepared["impact"], "none")
        self.assertEqual(prepared["edit"], card["edit"])
        for change in ({"edit": ""}, {"edit": "  "}, {"autoLog": True, "edit": "Use 21%."}):
            card.update(change)
            prepared.update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                prepare(spec)
            with self.subTest(migration=change), self.assertRaises(ValueError):
                build(papers, images, spec["date"])

    def test_errata_ledger_is_private_and_separate_from_current_decisions(self):
        from read_review import main as read_main, review
        spec = sample()
        cards = spec["papers"]["Demo"]["cards"]
        for key in ("q2", "q3", "q4"):
            cards[key] = dict(cards["q1"])
        cards["q5"] = dict(cards["q1"], impact="label")
        cards["q6"] = dict(cards["q1"], impact="label")
        cards["q7"] = dict(cards["q1"], impact="holds")
        cards["q8"] = dict(cards["q1"], keep=True)
        cards["q9"] = dict(cards["q1"], impact="substantial")
        papers, images = prepare(spec)
        earlier = dict(issue="Agree", vote="Disagree", alternative="INACTIVE")
        papers["Demo"]["cards"]["q5"]["history"] = dict(
            finding="Earlier wording", edit="Earlier proposal", response=earlier)
        html = build(papers, images, spec["date"])
        record = embedded(html, "data")["Demo"]
        replies = record["seeds"]
        replies["q1"].update(issue="Agree", vote="Agree")
        replies["q2"].update(issue="Agree", vote="Disagree")
        replies["q3"].update(issue="Agree", vote="Suggest", alternative="Use the fraction.")
        replies["q4"].update(issue="Suggest", issueNote=" ", vote="Suggest", alternative="INACTIVE")
        replies["q5"].update(**earlier, flag="Check the count.")
        replies["q6"].update(issue="Agree", vote="Agree")
        paper = dict(version=record["key"], last="q5", answers=replies, dim=0, subject="", group="subject", notes={})
        book = dict(version=embedded(html, "contract")["version"], paper="Demo", papers={"Demo": paper})
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "index.html"
            path.write_text(html, encoding="utf8")
            path.with_name("responses.json").write_text(json.dumps({"revision": 3, "book": book}), encoding="utf8")
            counts = review(path, include=True)["papers"]["Demo"]
            rows = counts.pop("responses")
            self.assertEqual(counts, dict(items=6, answered=3, open=3, agreed_edits=1, informational=3, flags=1))
            self.assertFalse(rows[4]["required"] or rows[5]["agreed_edit"])
            self.assertEqual(rows[4]["recommendation"]["answer"], "Logged only")
            self.assertNotIn("Earlier proposal", json.dumps(rows))
            with patch("sys.argv", ["read_review.py", str(path), "--paper", "Demo", "--errata"]), \
                    contextlib.redirect_stdout(io.StringIO()) as stream:
                read_main()
            ledger = json.loads(stream.getvalue())
            self.assertEqual(ledger, review(path, errata=True))
            self.assertEqual(ledger["revision"], 3)
            self.assertIn("Private", ledger["notice"])
            self.assertNotIn("INACTIVE", stream.getvalue())
            entries = ledger["papers"]["Demo"]["entries"]
            self.assertEqual([e["item"] for e in entries], list(cards)[:6])
            self.assertEqual([e["status"] for e in entries], ["Agreed privately", "Correction declined", "Alternative offered",
                                                              "Pending", "Withheld", "Logged only"])
            self.assertEqual(entries[2]["recommendation"]["text"], "Use the fraction.")
            self.assertEqual(entries[4]["impact_label"], "Labeling error")
            self.assertEqual(entries[4]["edit"], "Use 21%.")
            self.assertEqual(entries[4]["flag"], "Check the count.")
            self.assertEqual(len(entries[4]["earlier_answers"]), 1)
            self.assertEqual(entries[4]["earlier_answers"][0]["recommendation"]["answer"], "Disagree")
            self.assertEqual(entries[4]["earlier_answers"][0]["edit"], "Earlier proposal")
            self.assertEqual(entries[5]["earlier_answers"][0]["recommendation"]["answer"], "Agree")
            self.assertFalse(entries[5]["agreed_edit"])

    def test_each_proposal_has_an_explicit_kind(self):
        spec = sample()
        card = spec["papers"]["Demo"]["cards"]["q1"]
        del card["correction"]
        with self.assertRaises(ValueError):
            prepare(spec)
        for kind in ("analysis", "figure", "table", "other"):
            card["correction"] = dict(kind=kind)
            with self.assertRaises(ValueError):
                prepare(spec)
        card["correction"] = dict(kind="label")
        prepare(spec)

    def test_requires_results_before_reanalysis_vote(self):
        spec = sample()
        card = spec["papers"]["Demo"]["cards"]["q1"]
        correction = dict(kind="analysis",state="verified",summary="No direction change.",
                          method="Compare all years.",trace="Demo output",tables=[
                              dict(title="Change",rows=[["Old","New"],["6","8"]])])
        card["correction"] = correction
        card["links"]["2"] = "Compare definitions."
        data = embedded(build(*prepare(spec), spec["date"]), "data")["Demo"]["cards"]["q1"]
        self.assertEqual(data["dims"],[1,2])
        self.assertEqual(data["correction"]["tables"][0]["rows"][1], ["6","8"])
        for change in (dict(summary=""), dict(state="unknown"), dict(tables=[]), dict(kind="figure"),
                       dict(state="pending"), dict(tables=[dict(title="Wrong",rows=[[1,2],[3]])])):
            card["correction"] = dict(correction,**change)
            with self.assertRaises(ValueError):
                prepare(spec)
        card["correction"] = dict(kind="analysis",state="pending",summary="Missing survey wave.",trace="Inventory")
        html = build(*prepare(spec), spec["date"])
        d = embedded(html,"data")["Demo"]
        d["seeds"]["q1"].update(issue="Agree", vote="Agree")
        pr = dict(version=d["key"], last="q1",answers=d["seeds"],dim=0,subject="",group="subject",notes={})
        book = dict(version=embedded(html,"contract")["version"],paper="Demo",papers={"Demo":pr})
        with tempfile.TemporaryDirectory() as tmp:
            from read_review import review
            path=Path(tmp)/"index.html"
            path.write_text(html,encoding="utf8")
            path.with_name("responses.json").write_text(json.dumps(dict(revision=1,book=book)),encoding="utf8")
            row=review(path,include=True)["papers"]["Demo"]["responses"][0]
            self.assertFalse(row["agreed_edit"])
            self.assertEqual(row["recommendation"]["answer"],"Awaiting analysis")
            self.assertEqual(row["dimensions"],["R1","R2"])

    def test_cli_preserves_previous_html(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp) / "spec.json", Path(tmp) / "review.html"
            src.write_text(json.dumps(sample()), encoding="utf8")
            with patch("sys.argv", ["author_review.py", str(src), str(dst)]), contextlib.redirect_stdout(io.StringIO()):
                main()
                original = dst.read_bytes()
                with self.assertRaises(FileExistsError):
                    main()
                self.assertEqual(dst.read_bytes(), original)


class MigrationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.spec = sample()
        self.paper = self.spec["papers"]["Demo"]
        self.paper["doi"] = ""
        self.cards = self.paper["cards"]
        for key in ("q2", "q3", "q4"):
            self.cards[key] = dict(self.cards["q1"], topic=key)
        self.old = self.root / "archive" / "index.html"
        self.current = self.root / "author" / "index.html"
        html = build(*prepare(self.spec), self.spec["date"])
        self.save(self.old, html, dict(q1=dict(issue="Agree", vote="Disagree"),
                                       q2=dict(issue="Disagree"), q3=dict(issue="Agree", vote="Agree"),
                                       q4=dict(issue="Agree", vote="Agree")))

    def save(self, path, html, changes=None):
        doc = embedded(html, "data")["Demo"]
        answers = doc["seeds"]
        for key, response in (changes or {}).items():
            answers[key].update(response)
        saved = dict(version=doc["key"], last="q1", answers=answers, dim=0,
                     subject="", group="subject", notes={"C1": ""})
        book = dict(version=embedded(html, "contract")["version"], paper="Demo", papers={"Demo": saved})
        path.parent.mkdir(exist_ok=True)
        path.write_text(html, encoding="utf8")
        path.with_name("responses.json").write_text(json.dumps(dict(revision=1, book=book)), encoding="utf8")

    def eligible(self, path):
        from export_paper import eligible
        return set(eligible(dict(review="index.html", revision=1, paper="Demo", title=self.paper["title"],
                                 doi=self.paper["doi"]), path.parent))

    def test_prior_disagreements_survive_multiple_reclassifications(self):
        from disclosure import included
        from read_review import review
        self.cards["q1"]["impact"] = "label"
        self.cards["q2"]["impact"] = "holds"
        self.cards["q4"]["edit"] = "Use a rate per journey instead."
        src = self.root / "review.json"
        src.write_text(json.dumps(self.spec), encoding="utf8")
        with patch("sys.argv", ["author_review.py", str(src), str(self.current), "--previous", str(self.old)]), \
                contextlib.redirect_stdout(io.StringIO()):
            main()
        self.save(self.current, self.current.read_text(encoding="utf8"))
        result = review(self.current, include=True)["papers"]["Demo"]
        self.assertEqual((result["open"], result["agreed_edits"], result["flags"]), (1, 1, 0))
        self.assertEqual([r["item"] for r in result["responses"] if included(r)], ["q3"])
        self.assertEqual(self.eligible(self.current), {"q3"})
        self.assertEqual(self.eligible(self.old), {"q3", "q4"})
        self.cards["q1"]["edit"] = "Use 21 per cent."
        self.cards["q2"]["impact"] = "label"
        new = prepare(self.spec)
        migrate(*new, self.current)
        path = self.root / "next" / "index.html"
        self.save(path, build(*new, self.spec["date"]))
        self.assertEqual(self.eligible(path), {"q3"})

    def test_accepting_assessment_alone_does_not_release_declined_proposal(self):
        from disclosure import included
        from read_review import review
        self.cards["q1"]["keep"] = True
        later = prepare(self.spec)
        migrate(*later, self.old)
        self.save(self.current, build(*later, self.spec["date"]), {"q1": dict(issue="Agree")})
        row = review(self.current, include=True)["papers"]["Demo"]["responses"][0]
        self.assertTrue(row["complete"])
        self.assertFalse(included(row))
        self.cards["q1"].update(keep=False, impact="label")
        label = prepare(self.spec)
        migrate(*label, self.current)
        last = self.root / "round3" / "index.html"
        self.save(last, build(*label, self.spec["date"]))
        self.assertNotIn("q1", self.eligible(last))
        self.cards["q1"]["impact"] = "none"
        renewed = prepare(self.spec)
        migrate(*renewed, last)
        approved = self.root / "round4" / "index.html"
        self.save(approved, build(*renewed, self.spec["date"]), {"q1": dict(issue="Agree", vote="Agree")})
        self.assertIn("q1", self.eligible(approved))

    def test_new_evidence_identity_reopens_only_affected_item(self):
        from read_review import review
        self.cards["q3"].update(evidence_sha256="a"*64, occurrences=["table1.a"])
        updated = prepare(self.spec)
        migrate(*updated, self.old)
        self.save(self.current, build(*updated, self.spec["date"]))
        rows = review(self.current, include=True)["papers"]["Demo"]["responses"]
        row = rows[2]
        self.assertEqual(row["evidence_sha256"], "a"*64)
        self.assertEqual(row["occurrences"], ["table1.a"])
        self.assertEqual([r["item"] for r in rows if r["agreed_edit"]], ["q4"])
        for invalid in (dict(evidence_sha256="123"), dict(occurrences=["id", "id"])):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.cards["q3"].update(evidence_sha256="a"*64, occurrences=["table1.a"])
                self.cards["q3"].update(invalid)
                prepare(self.spec)

    def test_approval_of_a_new_proposal_does_not_release_an_old_refusal(self):
        from disclosure import check_package_disclosure
        old_edit = self.cards["q1"]["edit"] = "Use the exact percentage."
        self.save(self.old, build(*prepare(self.spec), self.spec["date"]),
                  {"q1": dict(issue="Agree", vote="Disagree")})
        self.cards["q1"]["edit"] = "Remove the rounded figure."
        revised = prepare(self.spec)
        migrate(*revised, self.old)
        self.save(self.current, build(*revised, self.spec["date"]), {"q1": dict(issue="Agree", vote="Agree")})
        folder = self.root / "reader"
        folder.mkdir()
        (folder / "Errata.md").write_text(old_edit)
        with self.assertRaisesRegex(ValueError, "copied wording"):
            check_package_disclosure(self.current, "Demo", folder)
        self.cards["q1"].update(impact="label", edit=old_edit)
        renewed = prepare(self.spec)
        migrate(*renewed, self.current)
        last = self.root / "round3" / "index.html"
        self.save(last, build(*renewed, self.spec["date"]))
        self.assertNotIn("q1", self.eligible(last))

    def test_legacy_minor_auto_log_is_rejected_even_with_a_valid_contract(self):
        # Reconstruct a pre-fix v4 review. Its old automatic designation is not approval.
        data, images = prepare(self.spec)
        html = build(data, images, self.spec["date"])
        before = dump(data)
        data["Demo"]["cards"]["q3"]["autoLog"] = True
        updated = contract_for(data, images)
        data["Demo"]["key"] = updated["papers"]["Demo"]["version"]
        html = html.replace(before, dump(data)).replace(dump(embedded(html, "contract")), dump(updated))
        self.save(self.current, html)
        with self.assertRaisesRegex(ValueError, "Only a verified labeling error"):
            self.eligible(self.current)
        from review_server import ReviewServer
        with self.assertRaisesRegex(ValueError, "Only a verified labeling error"):
            ReviewServer(self.current)

    def test_revised_evidence_cannot_reuse_prior_agreement(self):
        self.cards["q3"]["rows"] = [["Trips", "Share"], [20, "20%"]]
        new = prepare(self.spec)
        migrate(*new, self.old)
        self.save(self.current, build(*new, self.spec["date"]))
        self.assertEqual(self.eligible(self.current), {"q4"})
        html = self.current.read_text(encoding="utf8").replace("Use 21%.", "Use 20%.")
        self.current.write_text(html, encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Review content changed"):
            self.eligible(self.current)

    def test_active_veto_and_flag_exclude_labels(self):
        for card in self.cards.values():
            card["impact"] = "label"
        html = build(*prepare(self.spec), self.spec["date"])
        self.save(self.current, html, dict(q1=dict(issue="Agree", vote="Disagree"),
                                          q2=dict(issue="Disagree"), q3=dict(flag="Check this.")))
        self.assertEqual(self.eligible(self.current), {"q4"})

    def test_dropped_item_cannot_silently_lose_a_veto(self):
        del self.cards["q1"]
        with self.assertRaisesRegex(ValueError, "Keep each earlier"):
            migrate(*prepare(self.spec), self.old)


if __name__ == "__main__":
    unittest.main()
