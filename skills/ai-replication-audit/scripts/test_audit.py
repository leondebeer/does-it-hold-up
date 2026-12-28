"""Regression checks for the author-facing workflow. Uses only the fictional inputs."""
from copy import deepcopy
from io import BytesIO
import base64
import json
import re
from pathlib import Path
import tempfile
import unittest

from PIL import Image
import render_card
from card_data import SCOPE_NOTE, scorecard_groups

from check_record import compare, errata, numeric
from check_trace import digest, local_file, read
from dashboard import build, html, exports
from paper_pages import controls, front_page
from check_designs import CATALOG, assess
from demo import example, ASSETS
from render_card import checked, render, save_card, save_png
from score_points import score, portfolio, reviewed, open_locations, fraction
from test_designs import resumed


def description(source):
    with Image.open(source) as png:
        return png.text["Description"]


def chart_text(page):
    """Read only the assessments table. Evidence and corrections retain their numbers."""
    chart = re.search(r'<section class="chart">(.*?)</section>', page, re.S)[1]
    return " ".join(re.sub(r"<[^>]+>", " ", chart).split())


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.plan, self.results, self.card = [
            json.loads((ASSETS / f"example_{name}.json").read_text(encoding="utf-8"))
            for name in ("plan", "checks", "card")]

    def assert_descriptions_only(self, text):
        """Counts are public. Raw points, marks and composite verdicts are private."""
        text = re.sub(r"\b\d{4}[a-z]?\b", "", text)
        text = re.sub(r"\b\d+(?= (?:of |(?:selected )?claims?\b|(?:solo )?papers?\b|"
                      r"Reproduced|Robust|Supported|Sensitive|Unstable|Not |Undetermined|Unsupported|Qualified|Withheld))",
                      "", text)
        self.assertNotRegex(text, r"(?i)fully replicated|partially replicated|not replicated|overall|\d{2,}|\*")

    def test_each_card_uses_its_own_author_claims_years_and_key(self):
        from paper_pages import header, scorecard, paper_row
        for count, name in [(2, "Val Lee"), (7, "María de la Cruz")]:
            solo = self.card["papers"][0]
            joint = dict(solo, year="2020", authorship="coauthored", name="Private paper")
            joint["claims"] = [dict(solo["claims"][0], code=f"F{j}", points=[0, 80, 80],
                                    assessments=["Not reproduced", "Sensitive", "Qualified"])
                               for j in range(count)]
            data = dict(self.card, author=name, papers=[solo, joint],
                        materials_url=f"https://example.org/papers-{count}")
            rows = checked(data)
            page = header(data) + scorecard(data, rows, [])
            alt = render(data)[1]
            for text in (page, alt):
                self.assertIn(name, text)
                self.assertIn(f"example.org/papers-{count}", text)
                self.assertIn(f"{count+1} claims across 2 papers", text)
                self.assertIn(SCOPE_NOTE, text)
                self.assertNotIn("Private paper", text)
                self.assertIn(f"{count} Not reproduced", text)
                self.assertIn(f"{count} Sensitive", text)
                self.assertIn(f"{count} Qualified", text)
            self.assertIn(f'class="verdict limited">{count} Sensitive</b>', page)
            self.assertIn(f'class="verdict changed">{count} Not reproduced</b>', page)
            self.assertIn("1 claim in 1 solo paper", render(data, solo=True)[1])
            result = paper_row(dict(paper=dict(solo, year="2024b"), entry={}, id="x", items=[],
                                    summary=rows[0][1]), 0)
            self.assertIn('class="paperYear">2024b</span>', result)
            self.assertLess(result.index("2024b"), result.index("Transit survey"))
            self.assertIn('</small><span class="paperYear">', result)

    def test_long_titles_wrap_and_large_groups_count_claims(self):
        for title in ("Shortest", "A longer title " * 18, "x" * 105):
            lines, size = render_card._title_lines(title)
            self.assertEqual(size, render_card.TITLE_SIZE)
            self.assertTrue(all(render_card._width(line, size, "bold") <= 424 for line in lines))
        small = render(self.card)[0].height
        joint = dict(self.card["papers"][0], year="2010", authorship="coauthored")
        joint["claims"] = [dict(joint["claims"][0], code=f"C{i}") for i in range(299)]
        self.card["papers"].append(joint)
        groups = scorecard_groups(self.card, checked(self.card))[1]
        self.assertEqual([g["count"] for g in groups], [300, 1])
        self.assertGreater(render(self.card)[0].height, small)
        self.assertIn("300 Reproduced", render(self.card)[1])

    def test_single_png_embeds_unicode_description(self):
        image = Image.new("RGB", (4, 4))
        alt = "A− · Example\n作者"
        stream = BytesIO()
        save_png(image, alt, stream)
        self.assertEqual(description(stream), alt)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "scorecard.png"
            save_card(image, alt, path)
            self.assertEqual(list(path.parent.iterdir()), [path])
            self.assertEqual(path.read_bytes(), stream.getvalue())
            with self.assertRaisesRegex(ValueError, "fresh PNG"):
                save_card(image, alt, path)

    def test_public_assessment_is_independent_of_numeric_cutoff(self):
        from paper_pages import scorecard
        claim = self.card["papers"][0]["claims"][0]
        claim["assessments"] = ["Reproduced", "Sensitive", "Supported"]
        outputs = []
        for score_r2 in (70, 80):
            claim["points"] = [100, score_r2, 100]
            html = scorecard(self.card, checked(self.card), [])
            image, alt = render(self.card)
            for text in (chart_text(html), alt):
                self.assertIn("Sensitive", text)
                self.assertIn("Supported", text)
                self.assert_descriptions_only(text)
            outputs.append((front_page(self.card, checked(self.card)), html, image.tobytes(), alt))
        self.assertEqual(outputs[0], outputs[1])
        claim["points"][1] = None
        with self.assertRaisesRegex(ValueError, "robustness assessment"):
            checked(self.card)
        del claim["assessments"]
        self.assertIn("Reproducibility Not classified, Robustness Undetermined, Rigor Not classified",
                      render(self.card)[1])

    def test_overview_counts_checks_in_each_scope_without_naming_joint_papers(self):
        solo = self.card["papers"][0]
        joint = dict(solo, name="Private title", authorship="coauthored", claims=[
            dict(code="C1", main=True, points=[80, 80, 80],
                 assessments=["Qualified", "Robust with qualifications", "Unsupported"]),
            dict(code="C2", main=True, points=[70, 70, None],
                 assessments=["Not reproduced", "Sensitive", "Undetermined"]),
            dict(code="C3", main=True, points=[100, 80, 100])])
        self.card["papers"].append(joint)
        page = front_page(self.card, checked(self.card))
        self.assertNotIn("Private title", page)
        self.assertNotIn(solo["name"], page)
        self.assertIn("Blue marks a qualification", page)
        self.assertIn("Maroon indicates", page)
        both, alone = re.findall(r'<table class="tally".*?</table>', page, re.S)
        self.assertIn("12 checks", both)
        self.assertEqual(re.findall(r"<strong>(\d+)</strong>", both), ["3", "3", "2", "4"])
        self.assertEqual(re.findall(r'<td class="\w+">(\d+)</td>', both),
                         "1 1 1 1  1 2 0 1  1 0 1 2".split())
        self.assertIn("3 checks", alone)
        self.assertEqual(re.findall(r"<strong>(\d+)</strong>", alone), ["3", "0", "0", "0"])

    def test_assessments_match_verified_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            self.card["papers"][0]["claims"][0]["assessments"][1] = "Unstable"
            with self.assertRaisesRegex(ValueError, "assessments differ"):
                html(self.card, read(out/"links.json"), reviewed(out/"claims.json"))

    def test_external_titles_require_explicit_pilot_and_scope(self):
        row = self.card["papers"][0]
        row["authorship"] = "coauthored"
        self.card["scope"] = "External review of selected claims"
        # Neither the word External nor an author identifier releases joint work.
        self.card.update(author="A & B", orcid="0000-0000-0001-2344")
        self.assertNotIn(row["name"], render(self.card)[1])
        pilot = dict(self.card, review="external-pilot")
        for invalid in (dict(pilot, scope="Author-led review"), dict(pilot, review="external")):
            with self.assertRaisesRegex(ValueError, "external"):
                checked(invalid)
        with self.assertRaisesRegex(ValueError, "solo"):
            render(pilot, solo=True)
        for year in range(2019, 2024):
            pilot["papers"].append(dict(deepcopy(row), name="Other survey", year=str(year)))
        for recent in (False, True):
            _, alt = render(pilot, recent=recent)
            self.assertIn("External pilot of selected results for A & B", alt)
            self.assertIn("Selected claims.", alt)
            self.assertIn("Selected papers.", alt)
            self.assertIn("Transit survey.", alt)
            self.assertEqual(alt.count("survey. Reproducibility"), 6)
            self.assertNotIn("Solo-authored", alt)
            self.assertNotIn("self-audit", alt)
            self.assertNotIn("0000-0000-0001-2344", alt)
        self.assertIn('data-limit="top"', controls(6, False))
        self.assertNotIn('data-limit="top"', controls(6, False, pilot=True))
        images, _ = exports(pilot, len(pilot["papers"]))
        self.assertEqual(set(images), {"all-all-compact", "all-all-roomy"})
        for variant in images.values():
            png = BytesIO(base64.b64decode(variant["png"].split(",")[1]))
            self.assertEqual(description(png).count("survey. Reproducibility"), 6)

    def test_historical_import_identifies_unverified_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "demo"
            example(out, handoff=False)
            ledger = read(out / "claims.json")
            ledger["papers"][0]["review_mode"] = "historical"
            (out / "claims.json").write_text(json.dumps(ledger), encoding="utf-8")
            dest = out / "historical"
            dest.mkdir()
            (dest / "evidence.html").write_bytes((out / "evidence.html").read_bytes())
            build(self.card, read(out / "links.json"), dest, out / "claims.json")
            self.assertIn("Review unverified", description(dest / "scorecard.png"))
            self.assertIn("Historical audit · independent review unverified",
                          (dest / "index.html").read_text("utf-8"))

    def test_pilot_reports_and_author_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            links, ledger = read(out/"links.json"), read(out/"claims.json")
            self.card["papers"][0]["authorship"] = "coauthored"
            ledger["papers"][0]["authorship"] = "coauthored"
            (out/"claims.json").write_text(json.dumps(ledger), encoding="utf-8")
            self.card.update(scope="External review", author="A & B", orcid="0000-0000-0001-2344")
            evidence = reviewed(out/"claims.json")
            private = html(self.card, links, evidence)
            for term in ("Transit survey", "evidence.html", "The first group reported greater support"):
                self.assertNotIn(term, private)
            self.card["review"] = "external-pilot"
            dest = out/"selected"
            dest.mkdir()
            (dest/"evidence.html").write_bytes((out/"evidence.html").read_bytes())
            build(self.card, links, dest, out/"claims.json")
            self.assertEqual({f.name for f in dest.iterdir()}, {"evidence.html", "index.html", "scorecard.png"})
            page = (dest/"index.html").read_text(encoding="utf-8")
            self.assertEqual(page.count('href="https://orcid.org/0000-0000-0001-2344"'), 1)
            self.assertIn("<b>A &amp; B</b></a>", page)
            self.assertIn('href="evidence.html"', page)
            self.assertIn("The first group reported greater support", page)
            self.assertEqual(page.count("<article "), 1)
            self.assertNotIn('<button type="button" data-scope="solo"', page)
            for output in (chart_text(page), description(dest/"scorecard.png")):
                self.assertIn("Selected claims", output)
                self.assertIn("Selected papers", output)
                self.assertIn("Transit survey", output)
                self.assertNotIn("Solo-authored", output)
            with self.assertRaisesRegex(ValueError, "solo"):
                html(self.card, links, evidence, solo=True)

    def test_occurrences_and_disagreement(self):
        result = compare(self.plan, self.results)
        self.assertEqual((result["planned"],result["main_claims"],len(result["issues"])),(3,1,1))
        self.results["checks"][0]["raw"]["independent"] = "8.06"
        with self.assertRaises(ValueError):
            compare(self.plan, self.results)

    def test_errata_excludes_open_and_groups_repeated_corrections(self):
        self.results["checks"].pop(0)
        self.plan["occurrences"].append(dict(self.plan["occurrences"][-1],id="caption2"))
        self.results["checks"].append(dict(self.results["checks"][-1],id="caption2"))
        self.results["plan_sha256"] = digest(self.plan)
        output = errata(compare(self.plan,self.results),self.plan)
        self.assertTrue(output["private"])
        self.assertEqual(len(output["open"]),1)
        self.assertEqual(len(output["corrections"]),1)
        changes = output["corrections"][0]["occurrences"]
        self.assertEqual([x["id"] for x in changes],["appendix.A","caption2"])
        self.assertEqual(changes[0]["maintained"],"8.0 percentage points")

    def test_frozen_claim_cannot_disappear_or_become_supporting(self):
        self.plan["main_claims"].append("C2")
        self.plan["occurrences"][0]["claims"].append("C2")
        self.results["plan_sha256"] = digest(self.plan)
        paper = dict(self.card["papers"][0], id=self.plan["paper"], plan="plan.json", review_mode="demo")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ledger = folder/"claims.json"
            (folder/"plan.json").write_text(json.dumps(self.plan),encoding="utf-8")
            (folder/"checks.json").write_text(json.dumps(self.results),encoding="utf-8")
            def check():
                ledger.write_text(json.dumps({"papers":[paper]}),encoding="utf-8")
                return reviewed(ledger)
            with self.assertRaisesRegex(ValueError,"main claim IDs"):
                check()
            paper["claims"].append(dict(code="C2",main=False,marks=["O"],points=[None]*3))
            with self.assertRaisesRegex(ValueError,"main claim IDs"):
                check()
            paper["claims"][-1]["main"] = True
            result = check()[paper["id"]][1]
            self.assertEqual(result["fully_replicated"]["possible_full"],[1,2])
            paper["id"] = "wrong"
            with self.assertRaisesRegex(ValueError,"Wrong paper"):
                check()

    def test_no_return_is_not_a_failure_or_a_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            (out/"checks.json").write_text(json.dumps(dict(self.results,checks=[])),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Keep reproducibility open"):
                reviewed(out/"claims.json")
            ledger = read(out/"claims.json")
            ledger["papers"][0]["claims"][0].update(points=[None]*3,marks=["O"], assessments=["Undetermined"]*3)
            (out/"claims.json").write_text(json.dumps(ledger),encoding="utf-8")
            self.assertEqual(reviewed(out/"claims.json")[self.plan["paper"]][1]["coverage"]["checked"],0)

    def test_display_preserves_reviewed_points_and_papers(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            evidence = reviewed(out/"claims.json")
            links = read(out/"links.json")
            evidence["second"] = evidence[self.plan["paper"]]
            with self.assertRaisesRegex(ValueError,"every paper"):
                html(self.card,links,evidence)
            del evidence["second"]
            self.card["papers"][0]["claims"][0]["points"][0] = 90
            with self.assertRaisesRegex(ValueError,"scores differ"):
                html(self.card,links,evidence)

    def test_open_caption_stays_in_ledger_without_changing_the_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            self.results["checks"].pop()
            (out/"checks.json").write_text(json.dumps(self.results),encoding="utf-8")
            evidence = reviewed(out/"claims.json")
            status = "1 of 3 printed locations open"
            self.assertEqual(open_locations(evidence),status)
            page = html(self.card,read(out/"links.json"),evidence)
            self.assertNotIn(status, page)
            fresh = out / "updated"
            fresh.mkdir()
            (fresh/"evidence.html").write_bytes((out/"evidence.html").read_bytes())
            build(self.card, read(out/"links.json"), fresh, out/"claims.json")
            alt = description(fresh/"scorecard.png")
            self.assertNotIn(status, alt)
            self.assertNotIn(status, (fresh/"index.html").read_text(encoding="utf-8"))
            self.assertIn("Robustness Robust, Rigor Supported.", alt)
            self.assertNotIn("Undetermined", alt)
            self.assertEqual(evidence[self.plan['paper']][1]["fully_replicated"]["full"], 1)

    def test_record_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/"report.html").touch()
            (folder/"out").mkdir()
            with self.assertRaises(ValueError):
                local_file(folder/"out","../report.html",".html")
            (folder/"data.json").write_text('{"C1":1,"C1":2}',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Repeated JSON key"):
                read(folder/"data.json")

    def test_report_cannot_be_a_hard_link(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder/"private.html").touch()
            try:
                os.link(folder/"private.html", folder/"report.html")
            except OSError:
                self.skipTest("Hard links unavailable")
            with self.assertRaisesRegex(ValueError, "hard links"):
                local_file(folder, "report.html", ".html")

    def test_change_plan(self):
        self.plan["occurrences"][0]["location"] = "Revised"
        with self.assertRaisesRegex(ValueError, "amended"):
            compare(self.plan,self.results)

    def test_scope(self):
        self.plan["scope"] = "full"
        self.results["plan_sha256"] = digest(self.plan)
        with self.assertRaisesRegex(ValueError, "scope"):
            compare(self.plan,self.results)

    def test_precision_and_negative_zero(self):
        item = dict(printed="−0.30",numeric=dict(units="",rounding="half_even"))
        row = dict(status="choice",raw=dict(original="-0.305",maintained="-0.296"))
        self.assertEqual(numeric(item,row)["original"],"−0.30")
        item["numeric"]["rounding"] = "half_up"
        self.assertEqual(numeric(item,row)["original"],"-0.31")
        item["printed"] = "0.00"
        row["raw"]["original"] = "-0.001"
        self.assertEqual(numeric(item,row)["original"],"0.00")

    def test_missing_duplicate(self):
        row = self.results["checks"].pop()
        self.assertEqual(compare(self.plan,self.results)["open"],[row["id"]])
        self.results["checks"].append(self.results["checks"][0])
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            compare(self.plan,self.results)

    def test_frozen_catalog(self):
        plan, trace, previous = resumed()
        old = deepcopy(CATALOG)
        old["version"] = "previous-fixture"
        from check_designs import expand
        previous[1]["plan_sha256"] = digest(expand(previous[0],old)[0])
        plan["previous_sha256"] = digest(previous[1])
        previous = (*previous,old)
        trace["plan_sha256"] = assess(plan,previous=previous)["plan_sha256"]
        self.assertEqual(assess(plan,trace,previous)["status"],"covered")
        old["version"] = "changed"
        with self.assertRaisesRegex(ValueError, "Changed plan"):
            assess(plan,trace,previous)

    def test_score_unchanged_by_support(self):
        p = dict(self.card["papers"][0],id="a")
        before = score(p)
        p["claims"].append(dict(main=False,code="A",marks=["F"],points=[0,0,0]))
        self.assertEqual(score(p),before)

    def test_summary_unchanged_by_title_limit(self):
        papers = self.card["papers"]
        # Keep the overall average just below the strict A− cutoff.
        papers[0]["claims"][0]["points"] = [90, 100, 100]
        for i in range(12):
            papers.append(dict(deepcopy(papers[0]), year=str(2023-i)))
        papers[-1]["claims"][0].update(points=[0]*3, marks=["F"],
                                         assessments=["Not reproduced", "Unstable", "Unsupported"])
        papers[-1]["name"] = "Earliest survey"
        summary = portfolio(checked(self.card))
        self.assertEqual(summary["fully_replicated"]["full"], 12)
        self.assertEqual(summary["fully_replicated"]["failed"], 1)
        self.assertEqual(summary["overall"]["strict_grade"], "B")
        self.assertEqual(summary["overall"]["grade"], "A−")
        all_img, full = render(self.card)
        recent_img, recent = render(self.card, recent=True)
        for alt in (full, recent):
            self.assertIn("Solo-authored. Reproducibility 12 Reproduced / 1 Not reproduced", alt)
            self.assertNotIn("Overall", alt)
            self.assertIn("13 claims across 13 solo papers", alt)
            self.assert_descriptions_only(alt)
        self.assertLess(recent_img.height, all_img.height)
        self.assertEqual(full.count("survey. Reproducibility"), 13)
        self.assertEqual(recent.count("survey. Reproducibility"), 5)
        self.assertIn("Earliest survey.", full)
        self.assertNotIn("Earliest survey.", recent)
        self.assertIn("Earliest survey. Reproducibility Not reproduced", full)
        self.assertNotIn("Earliest survey. Reproducibility Not reproduced", recent)

    def test_authorship_is_explicit_before_real_titles_are_used(self):
        self.card["scope"] = "Author-led review"
        p = self.card["papers"][0]
        p.pop("authorship")
        for scope in ("Author-led review", "Fictional example", "Excludes fictional examples"):
            self.card["scope"] = scope
            with self.assertRaisesRegex(ValueError, "coauthored"):
                checked(self.card)
        p["authorship"] = "coauthored"
        _, alt = render(self.card)
        self.assertIn("All papers. Reproducibility Reproduced, Robustness Robust, Rigor Supported.", alt)
        self.assertNotIn("Coauthored", alt)
        self.assertNotIn("Solo-authored", alt)
        self.assertNotIn("Solo papers", alt)
        self.assertNotIn("Transit survey", alt)
        with self.assertRaisesRegex(ValueError, "No solo"):
            render(self.card, solo=True)

    def test_mixed_authorship_and_legacy_compatibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            evidence = reviewed(out/"claims.json")
            links = read(out/"links.json")
            row = self.card["papers"][0]
            row["claims"][0]["marks"] = ["Y"]
            other = dict(deepcopy(row), name="Confidential title", authorship="coauthored",
                         flag="Unshared feedback")
            self.card["papers"].append(other)
            links["2024 Confidential title"] = {"id":"other", "report":"unlisted.html",
                                                "claims":{"C1":{"name":"Hidden detail"}}}
            evidence["other"] = deepcopy(evidence[self.plan["paper"]])
            evidence["other"][1]["authorship"] = "coauthored"
            page = html(self.card, links, evidence)
            _, alt = render(self.card)
            for output in (chart_text(page), alt):
                self.assertNotIn("coauthored", output.lower())
                self.assertLess(output.index("All papers"), output.index("Solo-authored"))
                self.assertLess(output.index("Solo-authored"), output.index("Transit survey"))
                self.assertNotIn("Solo papers", output)
                self.assert_descriptions_only(output)
            for output in (page, alt):
                for value in ("Confidential title", "unlisted.html", "Hidden detail", "Unshared feedback"):
                    self.assertNotIn(value, output)
            self.assertEqual(page.count("<article "), 1)
            self.assertNotIn("Coauthored average", page)
            self.assertIn('<button type="button" data-scope="solo"', page)
            choices = re.search(r'<fieldset class="scopeSwitch">(.*?)</fieldset>', page, re.S)[1]
            self.assertEqual(re.findall(r'<button[^>]*>([^<]+)</button>', choices), ["All papers", "Solo only"])
            self.assertEqual(choices.count('class="choices"'), 1)
            self.assertIn('aria-controls="soloList"', page)
            self.assertIn('aria-expanded="true"', page)
            self.assertIn('id="soloList" role="group" aria-labelledby="soloHeading"', page)
            card = page.split('<section id="scorecard"', 1)[1]
            self.assertLess(card.index("Do the conclusions follow?"), card.index(SCOPE_NOTE))
            self.assertLess(card.index(SCOPE_NOTE), card.index("Assessments by claim"))
            self.assertLess(card.index("Transit survey"), card.index('class="methodLink"'))
            solo_page = html(self.card, links, evidence, solo=True)
            self.assertNotIn('<button type="button" data-scope="solo"', solo_page)
            for dashboard in (page, solo_page):
                self.assertEqual(dashboard.count('<style id="dashboard-theme" media="screen">'), 1)
                self.assertIn("prefers-color-scheme: dark", dashboard)
                for mode in ("auto", "site", "light", "dark"):
                    self.assertIn(f'data-theme="{mode}"', dashboard)
                self.assertNotIn("localStorage", dashboard)
            for output in (chart_text(solo_page), render(self.card, solo=True)[1]):
                self.assertNotIn("coauthored", output.lower())
                self.assertNotIn("All papers", output)
                self.assertIn("Solo-authored", output)
                self.assertNotIn("Solo papers", output)
                self.assertIn("Transit survey", output)
            for value in ("Confidential title", "unlisted.html", "Hidden detail", "Unshared feedback"):
                self.assertNotIn(value, solo_page)
            other["authorship"] = "solo"
            with self.assertRaisesRegex(ValueError, "authorship"):
                html(self.card, links, evidence)

    def test_group_grades_and_bounds_in_mixed_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            out = folder / "source"
            example(out, handoff=False)
            ledger = read(out / "claims.json")
            links = read(out / "links.json")
            joint = dict(deepcopy(self.card["papers"][0]), name="Private", authorship="coauthored")
            joint["claims"][0].update(points=[60, 60, None], assessments=["Qualified", "Sensitive", "Undetermined"])
            self.card["papers"].append(joint)
            key = "Confidential identifier"
            plan = dict(self.plan, paper=key)
            checks = dict(self.results, paper=key, plan_sha256=digest(plan))
            checks["checks"].pop()
            joint_dir = out / "joint"
            joint_dir.mkdir()
            for name, values in (("plan", plan), ("checks", checks)):
                (joint_dir / f"{name}.json").write_text(json.dumps(values), encoding="utf-8")
            ledger["papers"].append(dict(joint, id=key, plan="joint/plan.json", review_mode="demo"))
            links["2024 Private"] = {"id": key}
            (out / "claims.json").write_text(json.dumps(ledger), encoding="utf-8")
            # Bounds belong to the reviewed record, outside the public card.
            records = reviewed(out / "claims.json")
            self.assertEqual(records[key][1]["reproducibility"]["grade"], "D")
            self.assertEqual(records[key][1]["robustness"]["grade"], "D")
            self.assertEqual(records[key][1]["rigor"]["grade"], "Open")
            summary = portfolio(checked(self.card))
            self.assertEqual(summary["fully_replicated"]["possible_full"], [1, 1])
            self.assertEqual(summary["fully_replicated"]["open"], 1)
            self.assertEqual(summary["overall"]["assessed"], 5)
            self.assertEqual(summary["low"], 70)
            self.assertAlmostEqual(summary["high"], 260 / 3)
            for solo in (False, True):
                dest = folder / ("subset" if solo else "complete")
                dest.mkdir()
                (dest / "evidence.html").write_bytes((out / "evidence.html").read_bytes())
                build(self.card, links, dest, out / "claims.json", solo=solo)
                page = (dest / "index.html").read_text(encoding="utf-8")
                alt = description(dest / "scorecard.png")
                self.assertEqual({p.name for p in dest.iterdir()}, {"index.html", "scorecard.png", "evidence.html"})
                images = json.loads(re.search(r'id="images">([^<]+)</script>', page)[1])
                for output in (page, alt):
                    self.assertNotIn(key, output)
                    self.assertNotIn("2024 Private", output)
                for output in (chart_text(page), alt):
                    self.assertNotIn("coauthored", output.lower())
                    self.assertNotIn("Private", output)
                    self.assertEqual(output.count("All papers"), int(not solo))
                    self.assertIn("Solo-authored", output)
                    self.assertNotIn("Solo papers", output)
                    # A single-claim card includes the numerical evidence alongside its judgments.
                    self.assert_descriptions_only(output.replace("8.17 percentage points", ""))
                self.assertNotIn("printed locations open", page)
                self.assertNotIn("Printed locations", page)
                self.assertNotIn("Possible scores", chart_text(page))
                self.assertEqual("Undetermined" in chart_text(page), not solo)
                self.assertEqual("Undetermined" in alt, not solo)
                self.assertEqual(len(images), 2 if solo else 4)
                for name, image in images.items():
                    self.assertEqual(set(image), {"png"})
                    encoded = base64.b64decode(image["png"].split(",")[1])
                    text = description(BytesIO(encoded))
                    self.assertNotIn(key, text)
                    self.assertNotIn("Private", text)
                    self.assertNotIn("Coauthored", text)
                    include_joint = not solo and name.startswith("all-")
                    self.assertEqual("All papers." in text, include_joint)
                    self.assertEqual("Undetermined" in text, include_joint)
                if solo:
                    self.assertEqual((dest / "scorecard.png").read_bytes(), solo_png)
                    self.assertEqual(alt, solo_text)
                    self.assertNotIn("across 2 papers", page)
                else:
                    self.assertEqual(page.count('class="chartRow groupRow aggregate"'), 1)
                    self.assertIn("All papers. Reproducibility 1 Reproduced / 1 Qualified, Robustness 1 Robust / 1 Sensitive, Rigor 1 Supported / 1 Undetermined.", alt)
                    self.assertIn("All papers Reproducibility 1 Reproduced 1 Qualified Robustness 1 Robust 1 Sensitive Rigor 1 Supported 1 Undetermined", chart_text(page))
                    self.assertIn("Solo-authored. Reproducibility Reproduced, Robustness Robust, Rigor Supported.", alt)
                    self.assertIn("1 Undetermined", alt)
                    variant = images["solo-all-compact"]
                    solo_png = base64.b64decode(variant["png"].split(",")[1])
                    solo_text = description(BytesIO(solo_png))
            joint["claims"][0]["points"][2] = 80
            joint["claims"][0]["assessments"][2] = "Supported"
            with self.assertRaisesRegex(ValueError, "scores differ"):
                html(self.card, links, reviewed(out / "claims.json"), solo=True)

    def test_escaped_detail_and_report_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            evidence = reviewed(out/"claims.json")
            links = read(out/"links.json")
            entry = next(iter(links.values()))
            entry["claims"]["C1"]["name"] = "<em>Example</em>"
            page = html(self.card, links, evidence)
            self.assertIn("&lt;em&gt;Example&lt;/em&gt;", page)
            self.assertNotIn("<em>Example</em>", page)
            entry["report"] = "../evidence.html"
            with self.assertRaisesRegex(ValueError, "relative path"):
                build(self.card, links, out, out/"claims.json")

    def test_multiple_issues_stay_with_the_affected_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out, handoff=False)
            links = read(out/"links.json")
            paper = next(iter(links.values()))
            paper["notes"] = [dict(codes=["C1"], location="Table 1", title="A second check",
                                   body="Both areas point in the same direction.")]
            fresh = out/"linked"
            fresh.mkdir()
            (fresh/"evidence.html").write_bytes((out/"evidence.html").read_bytes())
            build(self.card, links, fresh, out/"claims.json")
            page = (fresh/"index.html").read_text(encoding="utf-8")
            self.assertIn("1 correction · 1 note", page)
            for target in re.findall(r'class="flag" href="#([^"]+)"', page):
                self.assertIn('id="' + target + '"', page)
            paper["notes"][0]["codes"] = ["missing"]
            with self.assertRaisesRegex(ValueError, "affected main results"):
                html(self.card, links, reviewed(out/"claims.json"))

    def test_open_grades_and_bounds(self):
        p = self.card["papers"][0]
        p["claims"][0].update(points=[None]*3, marks=["O"], assessments=["Undetermined"]*3)
        summary = checked(self.card)[0][1]
        self.assertEqual(summary["overall"]["grade"], "Open")
        self.assertEqual(summary["fully_replicated"]["possible_full"], [0, 1])
        _, alt = render(self.card)
        self.assertIn("Awaiting evidence", alt)
        self.assertIn("Reproducibility Undetermined", alt)
        self.assertIn("Robustness Undetermined", alt)
        self.assertNotIn("Overall", alt)
        self.assert_descriptions_only(alt)
        self.assertEqual(fraction(summary["fully_replicated"]), "0–1/1")
        p["claims"][0].update(points=[100,None,100],marks=["Y"], assessments=["Reproduced","Undetermined","Supported"])
        summary = portfolio(checked(self.card))
        self.assertEqual(summary["fully_replicated"]["full"], 0)
        self.assertEqual(summary["overall"]["grade"], "Open")
        self.assertAlmostEqual(summary["low"], 200/3)
        self.assertEqual(summary["high"], 100)

    def test_demo(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"demo"
            example(out)
            page = (out/"index.html").read_text(encoding="utf8")
            paper = out / "Papers/P001"
            package = paper / "Replication"
            records = out / "Internal/ledger"
            self.assertEqual({f.name for f in paper.iterdir()}, {"Errata.md", "Errata.pdf", "Replication"})
            self.assertEqual({f.name for f in package.iterdir()}, {"README.md", "run.py"})
            self.assertEqual((package/"run.py").read_bytes(), (out/"Internal/P001/package/run.py").read_bytes())
            self.assertIn("first replication package", (package/"README.md").read_text(encoding="utf-8"))
            erratum = (paper / "Errata.md").read_text(encoding="utf-8")
            self.assertIn("Support for transit was eight percentage points higher in group A.", erratum)
            self.assertIn("Labeling issues", erratum)
            self.assertIn("7.0 percentage points", erratum)
            self.assertIn("8.0 percentage points", erratum)
            self.assertIn('href="Papers/P001/Replication/README.md">Replication', page)
            report = (out/"Audit/P001/index.html").read_text(encoding="utf-8")
            self.assertIn('href="../../Papers/P001/Replication/README.md"', report)
            self.assertIn("Reproducibility · Reproduced", report)
            self.assertNotIn("Reproducibility · 100", report)
            self.assertEqual(read(records/"claims.json")["papers"][0]["claims"][0]["points"], [100, 100, 100])
            self.assertIn('href="Papers/P001/Errata.pdf">Errata PDF', page)
            self.assertNotIn('href="Internal/', page)
            self.assertIn("Transit survey 2024 · Solo-authored", chart_text(page))
            self.assertIn("Open claim and evidence", chart_text(page))
            for value in ("Reproduced", "Robust", "Supported"):
                self.assertIn(value, chart_text(page))
            self.assertIn("8.17 percentage points", chart_text(page))
            self.assertNotIn("Reproducibility · 100", chart_text(page))
            self.assertNotIn('class="fraction"', page)
            self.assertNotIn('class="raw"', page)
            self.assertNotIn("<sup>", page)
            self.assertEqual(re.findall(r'<dt>\w+ <b>([^<]+)</b></dt>', page), ["Reproduced", "Robust", "Supported"])
            self.assertNotIn("3 of 3 checked · 0 open", page)
            self.assertIn("The author has the final say", page)
            self.assertIn("Protocol version · " + self.card["version"], page)
            self.assertEqual(read(records/"errata.json")["corrections"][0]["issue"], "E1")
            self.assertNotRegex(page, r"(?i)fully replicated|partially replicated|not replicated|overall grade")
            self.assertIn("Open claim and evidence", page)
            self.assertIn('href="#method"', page)
            self.assertIn('id="method"', page)
            self.assertEqual(page.count('class="threeQ"'), 2)
            self.assertNotIn('class="gradeA"', page)
            self.assertNotIn('class="gradeA−"', page)
            self.assertEqual(page.count('class="brand"'), 3)
            self.assertIn('id="overview" class="view" data-name="Audit overview"', page)
            self.assertIn('href="#scorecard">View scorecard', page)
            self.assertIn('id="scorecard" class="view" hidden', page)
            self.assertIn('href="#overview">← Audit overview', page)
            self.assertNotIn('data-threshold', page)
            self.assertNotIn('id="papers"', page)
            self.assertIn('href="Audit/P001/index.html"', page)
            self.assertIn("The first group reported greater support for transit.", page)
            self.assertIn("The two groups differed by eight percentage points.", page)
            self.assertIn("8.17 percentage points", page)
            self.assertIn("7.0 percentage points", page)
            self.assertIn("8.0 percentage points", page)
            self.assertIn("Independent check", report)
            self.assertEqual((out/"Internal/P001/first-output/sensitivity.txt").read_text(),"8.17 percentage points")
            targets = set(re.findall(r' id="([^"]+)"', page))
            self.assertTrue(set(re.findall(r'href="#([^"]+)"', page)) <= targets)
            for element in ("paperLink", "claimLink", "flag"):
                self.assertRegex(page, f'class="{element}" href="#paper-')
            images = json.loads(re.search(r'id="images">([^<]+)</script>', page)[1])
            self.assertEqual(set(images), {"all-all-compact", "all-all-roomy"})
            default = images["all-all-compact"]
            self.assertEqual(base64.b64decode(default["png"].split(",")[1]), (out/"scorecard.png").read_bytes())
            self.assertFalse((out/"scorecard.alt.txt").exists())
            self.assertNotIn('id="text"', page)
            for variant in images.values():
                self.assertEqual(set(variant), {"png"})
                png = BytesIO(base64.b64decode(variant["png"].split(",")[1]))
                self.assertEqual(description(png), description(out/"scorecard.png"))
            with self.assertRaises(FileExistsError):
                example(out)
            # Link checks run before replacing any existing output.
            links = read(records / "links.json")
            entry = next(iter(links.values()))
            self.assertEqual(entry["package_kind"], "original")
            evidence = reviewed(records / "claims.json")
            entry["package_kind"] = "unknown"
            with self.assertRaises(ValueError):
                html(self.card, links, evidence)
            entry["package_kind"] = "updated"
            updated = 'href="Papers/P001/Updated%20replication/README.md">Updated replication'
            self.assertIn(updated, html(self.card, links, evidence))
            del entry["package_kind"]
            self.assertIn(updated, html(self.card, links, evidence))
            entry["package_kind"] = "original"
            for path in (paper / "Errata.md", paper / "Errata.pdf", package / "README.md"):
                other = path.with_suffix(".missing")
                path.rename(other)
                with self.assertRaises(FileNotFoundError):
                    build(self.card, links, out, records / "claims.json")
                other.rename(path)
            entry["handoff"] = "Papers/../Internal"
            with self.assertRaisesRegex(ValueError, "Papers"):
                html(self.card, links, reviewed(records / "claims.json"))


if __name__ == "__main__":
    unittest.main()
