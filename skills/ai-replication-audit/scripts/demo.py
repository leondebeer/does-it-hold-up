"""Run a fictional comparison, export a corrected paper and link it to a scorecard."""
import argparse
import json
from hashlib import sha256
import shutil
import subprocess
import sys
from check_package import inspect
from pathlib import Path
from urllib.parse import quote
from check_record import compare, render, save_record
from dashboard import build
from native_package import package_folder

ASSETS = Path(__file__).resolve().parents[1]/"assets"
PACKAGE_KIND = "original"


def package(directory):
    """Only the known, self-contained fictional example below is executed."""
    bundle = directory / "package"
    bundle.mkdir()
    (bundle/"run.py").write_text(
        "from pathlib import Path\n"
        "# Rows are fictional areas. Columns are group A yes, group B yes and sample per group.\n"
        "areas = [(118,100,200), (172,150,300)]\n"
        "gaps = [100*(a-b)/n for a,b,n in areas]\n"
        "points = 100 * sum(a-b for a,b,n in areas)/sum(n for a,b,n in areas)\n"
        "equal = sum(gaps)/len(gaps)\n"
        "Path('sensitivity.txt').write_text(f'{equal:.2f} percentage points',encoding='utf-8')\n"
        "Path('table.txt').write_text(f'{points:.1f} percentage points',encoding='utf-8')\n",
        encoding="utf-8")
    (bundle/"README.md").write_text(
        "# Fictional transit survey\n\nWe prepared this first replication package for the audit. "
        "The script contains all the fictional survey counts.\n\n"
        "Run `python -B run.py` in this folder with Python 3.10 or newer. "
        "`table.txt` gives the eight-point difference in Table 1. "
        "`sensitivity.txt` gives the difference when both areas have equal weight.\n",encoding="utf-8")
    plan = dict(scope="Fictional Table 1", main_claims=["C1"], versions={"Python":sys.version.split()[0]},
                entry="run.py", scripts={"run.py":[]}, inputs={}, support=["README.md"],
                outputs={f:dict(claims=["C1"],exhibit=target,script="run.py",inputs=[])
                         for f,target in [("table.txt","Table 1"),("sensitivity.txt","Equal-area check")]})
    for name, expected in (("table.txt", b"8.0 percentage points"), ("sensitivity.txt", b"8.17 percentage points")):
        plan["outputs"][name]["expected_sha256"] = sha256(expected).hexdigest()
    (directory/"manifest.json").write_text(json.dumps(plan,indent=2),encoding="utf-8")
    pre = inspect(plan,bundle,())
    if pre["status"] != "preflight":
        raise ValueError(pre["findings"])
    results = []
    for name in ("first","second"):
        folder = directory/name
        shutil.copytree(bundle,folder)
        if inspect(plan,folder,())["sha256"] != pre["sha256"]:
            raise ValueError("Fixture changed")
        subprocess.run([sys.executable,"-I","-B","run.py"],cwd=folder,check=True,timeout=15)
        root = directory/(name+"-output")
        root.mkdir()
        for filename in plan["outputs"]:
            (folder/filename).rename(root/filename)
        results.append(root)
    final = inspect(plan,bundle,results)
    (directory/"package-test.json").write_text(json.dumps([pre,final],indent=2),encoding="utf-8")
    if final["status"] != "runs_agree":
        raise ValueError(final["findings"])
    # Independent calculation from response shares, separate from the packaged implementation.
    gaps = [100*(118/200-100/200),100*(172/300-150/300)]
    alternative = (results[0]/"sensitivity.txt").read_text(encoding="utf-8")
    if min(gaps) <= 0 or alternative != f"{(gaps[0]+gaps[1])/2:.2f} percentage points":
        raise ValueError("Reassess sensitivity before scoring")
    return (results[0]/"table.txt").read_text(encoding="utf-8"), alternative


def export_example(work, paper, date, record):
    """Only the appendix caption changes. Keep the checked study script intact."""
    from export_paper import export

    correction, = (row for row in record["occurrences"] if row["status"] == "correction")
    body = (f"The caption reports a gap of {correction['printed']} in support for transit. "
            "Support was 58% in group A and 50% in group B. "
            f"The caption should report {correction['maintained']}, as in Table 1. "
            "The difference between groups is unchanged.")
    final = {"paper": paper.name, "doi": "", "as_of": date, "checks": [{
        "id": correction["id"], "category": "Labeling error", "dimensions": ["R1"],
        "erratum": {"status": "automatic", "text": body}}]}
    handoff = {
        "paper": paper.name, "title": "Transit survey", "author": "Transit survey team",
        "journal": "Fictional study", "doi": "", "as_of": date, "checks": "P001/final.json",
        "summary": {"ids": [correction["id"]], "text": "Support for transit was eight percentage points higher in group A. The main finding holds."},
        "entries": [{"ids": [correction["id"]], "heading": "Difference in transit support",
                     "location": correction["location"], "body": body}],
        "replication": {"kind": PACKAGE_KIND, "source": "P001", "readme": "README.md", "scripts": [{"original": "run.py"}]}}
    # Keep the two private JSON files out of the tested package and the export.
    for name in ("README.md", "run.py"):
        shutil.copyfile(work / "package" / name, work / name)
    (work / "final.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    source = work.parent / "P001-handoff.json"
    source.write_text(json.dumps(handoff, indent=2), encoding="utf-8")
    paper.parent.mkdir()
    export(source, paper)


def example(directory, *, handoff=True):
    def fixture(name):
        return json.loads((ASSETS/f"example_{name}.json").read_text(encoding="utf-8"))
    plan, checks = fixture("plan"), fixture("checks")
    record = compare(plan, checks)
    card = fixture("card")
    paper = card["papers"][0]
    reproducibility, robustness, rigor = paper["claims"][0]["assessments"]
    directory.mkdir(parents=True,exist_ok=False)
    # Scoring-only tests can exercise the dashboard without reviewed paper files.
    work = directory / "Internal/P001" if handoff else directory
    records = directory / "Internal/ledger" if handoff else directory
    report = directory / "Audit/P001/index.html" if handoff else directory / "evidence.html"
    if handoff:
        for folder in (work, records, report.parent):
            folder.mkdir(parents=True)
    display, alternative = package(work)
    if any(r["maintained"] != display for r in record["occurrences"]):
        raise ValueError("Computed output disagrees with evidence")
    save_record(records, record, plan)
    if handoff:
        export_example(work, directory / "Papers/P001", card["date"], record)
    label = package_folder(PACKAGE_KIND) if handoff else "Fictional package"
    package_link = f"../../Papers/P001/{quote(label)}/README.md" if handoff else "package/README.md"
    report.write_text(render(record, reader=True, audit_date=card["date"], version=card["version"]) +
        f'<p><a href="{package_link}">{label}</a> · Both clean runs reproduced the table and the alternative weights.</p>'
        '<p>Fictional demonstration with illustrative judgments.</p><h2>Evidence for each check</h2>'
        f'<p><b>Reproducibility · {reproducibility}</b> Both runs reproduce the gap in Table 1 exactly. '
        'Correcting the appendix caption from 7.0 to 8.0 percentage points leaves the finding unchanged.</p>'
        f'<p><b>Robustness · {robustness}</b> The gap is positive in each area. Giving the two areas '
        f'equal weight yields {alternative}, close to the original 8.0. This was the planned '
        'alternative for this fictional example.</p>'
        f'<p><b>Rigor · {rigor}</b> The claim describes the difference between the '
        'two surveyed groups. It makes no claim about causation or the whole population.</p>',
        encoding="utf-8")
    info = {"id":plan["paper"], "roles":"Fictional example with illustrative judgments.",
            "report":report.relative_to(directory).as_posix(),
            "lead":"Which group was more likely to support transit?",
            "intro":"The two groups differed by eight percentage points.",
            "setting":"The fictional survey included 500 people in each group across two areas.",
            "claims":{"C1":{
        "name":"The first group reported greater support for transit.",
        "description":"Support was 58% in the first group and 50% in the second. An appendix caption put the gap at seven points.",
        "location":"Table 1 and the appendix caption",
        "estimates":{"caption":"Difference in support, in percentage points",
                     "columns":["Comparison","Gap"],
                     "rows":[["Original sample weights",8.0],["Equal area weights",float(alternative.split()[0])]]},
        "reasons":["Both runs reproduce the eight-point gap exactly. Only the appendix caption needs correction.",
                   f"Both areas show higher support. Equal weighting gives a gap of {alternative}.",
                   "The claim is limited to a descriptive comparison of the surveyed groups."]}}}
    if handoff:
        info["handoff"] = "Papers/P001"
        info["package_kind"] = PACKAGE_KIND
    links = {paper["year"]+" "+paper["name"]:info}
    ledger = {"papers":[dict(paper, id=plan["paper"], plan="plan.json", review_mode="demo")]}
    for name, value in (("plan",plan),("checks",checks),("claims",ledger),("links",links),("card",card)):
        (records/(name+".json")).write_text(json.dumps(value,indent=2),encoding="utf-8")
    build(card,links,directory,records/"claims.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    example(cli.parse_args().directory)
