"""Check that planned input tests and discrepancy follow-ups received a disposition."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat

from check_package import checked_root, relative


def need(ok, why):
    if not ok:
        raise ValueError(why)


def text(s):
    return isinstance(s, str) and bool(s.strip())


def distinct(items):
    need(isinstance(items, list) and items and all(map(text, items))
         and len(set(items)) == len(items), "Expected distinct nonempty IDs")
    return set(items)


def digest(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode()).hexdigest()


def read(path):
    def pairs(items):
        obj = dict(items)
        need(len(items) == len(obj), "Repeated JSON key")
        return obj
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=pairs)
    digest(data)  # Reject NaN and infinity.
    return data


def regular_file(path):
    attrs = checked_root(path)
    need(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1,
         "Use a regular local file without hard links")
    return path


def local_file(root, name, suffix):
    """Resolve a reviewed relative file without following links out of the private tree."""
    need(text(name) and name.endswith(suffix), "Unexpected local file type")
    relative(name)
    path = root.absolute()
    for part in name.split("/"):
        need(re.fullmatch(r"[\w. -]+", part) and not part.endswith((" ", ".")),
             "Use a relative file inside the approved folder")
        path = path / part
    return regular_file(path)


def review(plan, results):
    claims = distinct(plan["main_claims"])
    need(text(plan["paper"]) and text(plan["version"]), "Specify paper and version")
    need(results["plan_sha256"] == digest(plan), "Changed plan. Save a dated amendment.")
    tests = plan["tests"]
    ids = distinct([r["id"] for r in tests])
    assigned, todo, blocked, changes = set(), [], [], []
    expected = set()
    for r in tests:
        affected = distinct(r["claims"])
        need(affected <= claims and text(r["input"]) and text(r["rule"]), r["id"])
        assigned.update(affected)
        expected.update((r["id"], b) for b in distinct(r["cases"]))
    need(assigned == claims, "Untraced main claim")
    for r in results["checks"]:
        key = (r["id"], r["case"])
        need(key in expected, "Unexpected or repeated branch")
        expected.remove(key)
        status = r["status"]
        need(status in {"verified", "explained", "repaired", "blocked", "open"}, "Unknown status")
        for field in ("evidence", "finding"):
            need(text(r.get(field)), "Document " + field)
        if status in {"verified", "explained", "repaired"}:
            need(text(r.get("independent")), "Show independent calculation or boundary test")
        if status in {"explained", "repaired"}:
            need(text(r.get("effect")), "Give consequence for estimates and use")
            changes.append(key)
        if status == "repaired":
            need(text(r.get("paired")), "Link old and corrected estimates")
        if status in {"blocked", "open"}:
            need(text(r.get("follow_up")), "Record the targeted question or constraint")
            (blocked if status == "blocked" else todo).append(key)
    seen = set()
    for a in results["anomalies"]:
        need(text(a["id"]) and a["id"] not in seen and a["test"] in ids, "Check discrepancy ID")
        seen.add(a["id"])
        need(text(a["signal"]) and text(a["resolution"]), "Document discrepancy")
        need(a["status"] in {"resolved", "blocked", "open"}, "Unknown disposition")
        if a["status"] != "resolved":
            (todo if a["status"] == "open" else blocked).append(a["id"])
        else:
            need(text(a.get("evidence")), "Link the resolution")
    carry = plan.get("carry", [])
    if carry:
        need(distinct(carry) <= seen, "Previous discrepancy disappeared")
    for key in ("starting_point", "favorable_review", "consequential_review"):
        need(text(results.get(key)), "Missing " + key)
    status = "unfinished" if todo or expected else "limited" if blocked else "covered"
    return dict(paper=plan["paper"], status=status, claims=len(claims),
                missing=sorted(expected), open=todo, limits=blocked, changes=changes,
                discrepancies=len(seen), plan_sha256=digest(plan))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan", type=Path)
    cli.add_argument("results", type=Path, nargs="?")
    a = cli.parse_args()
    plan = read(a.plan)
    if not a.results:
        print(digest(plan))
    else:
        summary = review(plan, read(a.results))
        print(json.dumps(summary, indent=2))
        raise SystemExit({"covered": 0, "limited": 1, "unfinished": 2}[summary["status"]])
