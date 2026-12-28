"""Fictional transit study with simulated reviewers, a saved decision and a reversal."""
import argparse
import json
from math import sqrt
from pathlib import Path
import shutil
from statistics import NormalDist

from author_review import build as questionnaire, prepare
from bind_review import bind
from check_designs import assess
from check_trace import digest, read
from dashboard import build
from demo import ASSETS, package
from export_paper import export, freeze_handoff
from reconcile_reviews import reconcile
from review_server import Store, read_contract


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf-8")


def evidence(folder, date):
    plan, checks = (read(ASSETS / ("example_" + n + ".json")) for n in ("plan", "checks"))
    plan["paper"] = checks["paper"] = "P001"
    checks["plan_sha256"] = digest(plan)
    checks["checks"][0]["why"] = "The abstract gives the correct gap and omits both denominators."
    # This variant adds two interview modes and a prespecified within-sample check.
    test = dict(id="support", input="Area totals from online and phone interviews", claims=["C1"],
                rule="Check the respondent gap under equal area weights and a common mix of interview modes.",
                designs=["core", "survey", "contrast"], difference=True, cases=["mode_mix"])
    design = dict(paper="P001", version="Fictional survey", revision=1, date=date,
                  main_claims=["C1"], tests=[test])
    frozen = assess(design)
    for name, value in (("plan", plan), ("trace-plan", design)):
        save(folder / (name + ".json"), value)
    shutil.copyfile(ASSETS / "designs.json", folder / "designs.json")
    observed, sensitivity = package(folder.parent / "P001")
    if observed != "8.0 percentage points" or sensitivity != "8.17 percentage points":
        raise ValueError("Check the fictional counts")
    save(folder / "checks.json", checks)
    # Model-based sensitivity for two fictional independent groups. Estimate the
    # variance once from yes/no counts and once from the proportions.
    se = 100 * sqrt((290 * 210 + 250 * 250) / 500**3)
    va, vb = (10000 * p * (1 - p) / 500 for p in (.58, .50))
    reference_se = sqrt(va + vb)
    normal = NormalDist()
    multiplier = normal.inv_cdf(.975) + normal.inv_cdf(.80)
    rows = [dict(id="support", case="contrast.direct", status="verified",
                 estimates=[58, 50], vcov=[va, 0, vb],
                 pair=[[100 * (290 - 250) / 500, se], [58 - 50, reference_se]],
                 evidence="Fictional independent groups in run.py",
                 finding="The difference is eight points. The model standard error is about 3.14 points.",
                 independent="Subtract the percentages and add the variances for disjoint groups.")]
    for case, value, reference, why in [
        ("core.sample", [200+300, 200+300], [500, 500], "Two disjoint areas per group."),
        ("core.definition", 100*(118+172-100-150)/500, 8, "58 percent minus 50 percent."),
        ("core.precision", se, reference_se,
         "The model assumes independent responses. The observed gap describes respondents only."),
        ("contrast.power", multiplier * se, multiplier * reference_se,
         "A two-sided normal approximation at 5% needs about 8.8 points for 80% power. "
         "The claim specifies no population effect or equivalence margin."),
        ("survey.missing", [1000, 0, 0, 0, 0], [1000, 0, 0, 0, 0], "All fictional responses are yes or no."),
        ("survey.weights", [200/500, 300/500], [.4, .6], "Both groups use the same area weights.")]:
        rows.append(dict(id="support", case=case, status="verified", pair=[value, reference],
                         evidence="Counts in run.py", finding=why, independent="Hand count. " + why))
    rows.append(dict(id="support", case="mode_mix", status="blocked", issue="mode",
                     evidence="The published totals combine phone and online responses.",
                     finding="The gap after balancing interview modes is unknown.",
                     follow_up="Request the counts by group, response and interview mode."))
    trace = dict(plan_sha256=frozen["plan_sha256"], checks=rows, attempts=[],
                 starting_point="Fictional area counts", favorable_review="Both area gaps are positive.",
                 consequential_review="Interview mode could account for the observed gap.",
                 anomalies=[dict(id="mode", test="support", status="blocked",
                                 signal="No counts by interview mode.", resolution="Request the mode breakdown.",
                                 open_dimensions=["robustness"],
                                 scope_reason="The respondent total is known. The planned comparison at a "
                                              "common mix of interview modes could differ.")])
    save(folder / "trace.json", trace)
    audit = assess(design, trace)
    # These three records test the format and adjudication logic. They are scripted illustrations.
    reviews = []
    for role in ("first", "second"):
        judgments = {f"C1/{dim}": dict(points=score, interpretation=result, evidence=reason)
                     for dim, score, result, reason in [
                         ("reproducibility", 100, "caption", "Both runs reproduce the eight-point gap in Table 1 exactly."),
                         ("robustness", None, "mode", "The totals combine both modes of interview."),
                         ("rigor", 100, "descriptive", "The claim refers only to respondents.")]}
        for dim, label in (("reproducibility", "Reproduced"), ("robustness", "Undetermined"),
                           ("rigor", "Supported")):
            judgments[f"C1/{dim}"]["assessment"] = label
        issues = dict(label=dict(severity="Labeling error", interpretation="caption",
                                 evidence="Table 1", affects=["C1/reproducibility"]))
        if role == "first":
            issues["base"] = dict(severity="Minor issue", interpretation="missing denominator",
                                  evidence="The abstract omits the group sizes.", affects=["C1/reproducibility"])
        reviews.append(dict(paper="P001", reviewer=role, plan_sha256=digest(plan), judgments=judgments,
                            issues=issues, checks_sha256=digest(checks), trace_sha256=audit["trace_sha256"],
                            missing_test="Check the respondent gap at equal mode weights once mode counts arrive."))
    pair = reconcile(plan, *reviews, design=audit, checks=checks)
    third = dict(paper="P001", reviewer="third", plan_sha256=digest(plan),
                 reviews_sha256=pair["reviews_sha256"],
                 decisions={"issue/base": dict(disposition="first", evidence="Abstract and Table 1",
                                              reason="The denominators help readers compare the groups.")})
    reconcile(plan, *reviews, third, design=audit, checks=checks)
    for row in [*reviews, third]:
        save(folder / (row["reviewer"] + ".json"), row)


def decisions(ledger, date):
    author = ledger / "author"
    author.mkdir()
    base = dict(subject="Transit", claim="C1", primary=1, links={"1": "Check both counts."},
                rows=[["Group", "Support", "Total"], ["A", 290, 500], ["B", 250, 500]],
                finding="Support was 58% in A and 50% in B.")
    cards = dict(
        q1=dict(base, topic="Group sizes", loc="Abstract", sources=["abstract"],
                intro="The abstract gives the gap.", why="Group sizes are missing from the abstract.",
                assessment="Adding the denominators would clarify the comparison.",
                impact="none", edit="Each group had 500 respondents.", correction=dict(kind="text")),
        q2=dict(base, topic="Difference", loc="Table 1", sources=["table"], impact="holds",
                intro="The table gives both shares.", why="Check the subtraction.",
                assessment="The difference is eight percentage points."),
        q3=dict(base, topic="Caption", loc="Appendix A", sources=["caption"], impact="label",
                intro="The caption says seven points.", why="The caption differs from Table 1.",
                assessment="The caption understates the difference by one point.",
                edit="The caption should say eight percentage points.", correction=dict(kind="label")),
        q4=dict(base, topic="Interview mode", loc="Table 1", sources=["table"],
                primary=2, links={"2": "Compare groups with the same mix of phone and online interviews."},
                intro="Table 1 combines phone and online interviews.",
                why="A different mix of interviews could explain part of the gap.",
                finding="Equal area weights give an 8.17-point difference. The table omits counts by interview mode.",
                assessment="We cannot tell whether the gap holds with the same mix of interview modes.",
                rows=[["Comparison", "Gap in percentage points"], ["As reported", "8.0"],
                      ["Equal area weights", "8.17"], ["Same interview mix", "Counts needed"]],
                impact="none", keep=True))
    sources = {k: dict(label=k, quote=q) for k, q in [
        ("abstract", "Support among respondents was eight points higher in A."),
        ("table", "A 58%, B 50%"), ("caption", "Seven percentage points")]}
    paper = dict(title="Transit survey", short="Transit", year="2024", journal="Fictional example",
                 doi="", claims=dict(C1=dict(statement="More respondents in A supported transit.")),
                 cards=cards, sources=sources)
    paper["items"] = dict(q1=["abstract.1"], q2=["table1.a"], q3=["appendix.A"], q4=[])
    data = dict(papers=dict(P001=paper), date=date)
    bind(data, ledger / "claims.json")
    save(ledger / "questions.json", data)
    papers, images = prepare(data)
    html = questionnaire(papers, images, date)
    (author / "index.html").write_text(html, encoding="utf-8")
    contract = read_contract(html.encode())
    current = papers["P001"]
    answers = current["seeds"]
    answers["q1"].update(issue="Agree", vote="Agree")
    answers["q4"].update(issue="Agree")
    session = dict(version=current["key"], last="q1", answers=answers, dim=0, subject="", group="subject", notes={"C1": ""})
    book = dict(version=contract["version"], paper="P001", papers=dict(P001=session))
    store = Store(author, contract)
    store.save(dict(revision=0, book=book))
    return store


def stage(internal, out, revision):
    ledger = internal / "ledger"
    card = read(ledger / "card.json")
    fit = dict(name="More respondents in A supported transit.", reason_items=[["q3"], ["q4"], ["q2"]], reasons=[
        "An appendix caption gives seven points. Both runs reproduce the eight-point gap in Table 1 exactly. "
        "The correction leaves the finding unchanged.",
        "Equal area weights give 8.17 points. The planned comparison balancing phone and online "
        "interviews remains open because the counts by interview mode are missing.",
        "The comparison describes the respondents."])
    entry = dict(id="P001", title="Transit survey", doi="", roles="Fictional study and simulated reviews.",
                 report="Audit/P001/index.html", handoff="Papers/P001", package_kind="original",
                 claims=dict(C1=fit), lead="Which group reported more support?",
                 intro="Support was 58% in group A and 50% in group B.",
                 notes=[dict(item="q4", codes=["C1"], title="Interview mode", location="Table 1",
                             body="Separate counts for phone and online interviews are needed for the planned comparison.")],
                 review=dict(path="author/index.html", revision=revision,
                             items=dict(q1=["abstract.1"], q2=["table1.a"], q3=["appendix.A"], q4=[])))
    links = {"2024 Transit survey": entry}
    save(ledger / "links.json", links)
    entries = [dict(ids=["q3"], heading="Difference in support", location="Appendix A",
                    body="The caption says seven points. The two shares differ by eight percentage points.")]
    if revision == 1:
        entries.append(dict(ids=["q1"], heading="Group sizes", location="Abstract",
                            body="The abstract omits the group sizes. Each group had 500 respondents."))
    spec = dict(paper="P001", as_of=card["date"], title=entry["title"], author="Fictional team",
                journal="Fictional example", doi="", entries=entries, revision=revision,
                summary=dict(ids=[item["ids"][0] for item in entries],
                             text="The main comparison holds. Support for transit was eight percentage points higher in group A."),
                review="ledger/author/index.html", replication=dict(source="P001/package", kind="original",
                readme="README.md", scripts=[dict(original="run.py")]))
    handoff = internal / "P001-handoff.json"
    save(handoff, spec)
    freeze_handoff(handoff)
    (out / "Papers").mkdir(parents=True)
    (out / "Audit/P001").mkdir(parents=True)
    export(handoff, out / "Papers/P001")
    build(card, links, out, ledger / "claims.json")


def example(root):
    root.mkdir(parents=True, exist_ok=False)
    internal = root / "Internal"
    ledger = internal / "ledger"
    ledger.mkdir(parents=True)
    (internal / "P001").mkdir()
    card = read(ASSETS / "example_card.json")
    evidence(ledger, card["date"])
    p = card["papers"][0]
    p["claims"][0]["points"][1] = None  # The interview-mode check is still open.
    p["claims"][0]["assessments"][1] = "Undetermined"
    names = ["first.json", "second.json", "third.json"]
    save(ledger / "claims.json", dict(papers=[dict(p, id="P001", plan="plan.json", reviews=names)]))
    save(ledger / "card.json", card)
    store = decisions(ledger, card["date"])
    archive = internal / "previous"
    stage(internal, archive, 1)
    shutil.copyfile(internal / "P001-handoff.json", archive / "handoff.json")
    shutil.copyfile(ledger / "links.json", archive / "links.json")
    resumed = Store(store.folder, store.spec)
    doc = resumed.read()
    doc["book"]["papers"]["P001"]["answers"]["q1"]["vote"] = "Disagree"
    resumed.save(doc)
    stage(internal, root, 2)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    example(cli.parse_args().directory)
