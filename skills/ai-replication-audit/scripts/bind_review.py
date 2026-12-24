"""Attach the evidence behind each question before the author sees it."""
import argparse
import json
from pathlib import Path

from check_trace import digest, local_file, need, read, regular_file
from score_points import reviewed


def claim_material(root, folder, spec, claim):
    """Include the claim's own support, including disputed checks, without unrelated judgments."""
    def load(name):
        return read(local_file(folder, name, ".json"))

    plan = load("trace-plan.json")
    trace = load("trace.json")
    tests = [t for t in plan["tests"] if claim in t["claims"]]
    test_ids = {t["id"] for t in tests}
    concerns = [r for r in trace["anomalies"] if r["test"] in test_ids]
    issues = {row["id"] for row in concerns}
    evidence = dict(tests=tests, anomalies=concerns,
                    checks=[r for r in trace["checks"] if r["id"] in test_ids],
                    attempts=[r for r in trace["attempts"] if r["issue"] in issues])
    reviews = [read(local_file(root, path, ".json")) for path in spec["reviews"]]
    prefix = claim + "/"
    linked = {"issue/" + key for r in reviews[:2] for key, item in r["issues"].items()
              if any(k.startswith(prefix) for k in item["affects"])}
    if len(reviews) == 3:
        decisions = reviews[2]["decisions"]
        linked.update(k for k, v in decisions.items()
                      if any(target.startswith(prefix) for target in v.get("replacement", {}).get("affects", [])))
        evidence["adjudication"] = {k: v for k, v in decisions.items()
                                    if k.startswith(prefix) or k in linked}
    evidence["reviews"] = [
        dict(judgments={k: v for k, v in r["judgments"].items() if k.startswith(prefix)},
             issues={k: v for k, v in r["issues"].items() if "issue/" + k in linked})
        for r in reviews[:2]]
    return digest(evidence)


def identities(ledger, pid, claims, items):
    records = {}
    reviewed(ledger, records=records, only=pid)
    spec = next(p for p in read(ledger)["papers"] if p["id"] == pid)
    folder = local_file(ledger.parent, spec["plan"], ".json").parent
    record = records[pid]
    rows = {row["id"]: row for row in record["occurrences"]}
    need(isinstance(items, dict) and items.keys() == claims.keys(), "Map every question before author review")
    need(set(claims.values()) == set(record["main_ids"]), "Review every main claim in this paper")
    mode = spec.get("review_mode", "full")
    material = {c: claim_material(ledger.parent, folder, spec, c) if mode == "full" else mode
                for c in set(claims.values())}
    result, mapped = {}, set()
    for key, claim in claims.items():
        ids = items[key]
        need(isinstance(ids, list) and all(isinstance(i, str) and i in rows for i in ids)
             and len(ids) == len(set(ids)), "Check the locations for " + key)
        need(not ids or any(claim in rows[i]["claims"] for i in ids),
             "The mapped locations do not cover the question's claim")
        mapped.update(ids)
        result[key] = digest(dict(paper=pid, item=key, claim=claim, verification=material[claim],
                                  evidence=[rows[i] for i in sorted(ids)]))
    need(mapped == rows.keys(), "Map every occurrence before author review")
    return result


def bind(data, ledger):
    """The opaque fingerprints go in the private questionnaire. Scores stay outside it."""
    for pid, paper in data["papers"].items():
        items = paper["items"]
        claims = {key: card["claim"] for key, card in paper["cards"].items()}
        fingerprints = identities(ledger, pid, claims, items)
        for key, card in paper["cards"].items():
            card.update(evidence_sha256=fingerprints[key], occurrences=sorted(items[key]))
    return data


def check_bound(source, pid, rows, items=None):
    """Recompute from the ledger at handoff and again at dashboard assembly."""
    ledger = source.parent.parent / "claims.json"
    bound = any("evidence_sha256" in r or "occurrences" in r for r in rows)
    if not bound:
        # Standalone questionnaires have no scores. Only explicitly identified examples
        # and historical imports can use unbound responses with a scoring ledger.
        if not ledger.exists() and not ledger.is_symlink() and items is None:
            return
        spec = read(regular_file(ledger))
        need(any(p["id"] == pid and p.get("review_mode") in ("demo", "historical")
                 for p in spec["papers"]), "Bind this review to its evidence before export")
        return
    mapping = {r["item"]: r.get("occurrences") for r in rows}
    if items is not None:
        need(mapping == {k: sorted(v) for k, v in items.items()},
             "Review mapping changed. Reopen the affected questions before export.")
    current = identities(regular_file(ledger), pid, {r["item"]: r["claim"] for r in rows}, mapping)
    changed = [r["item"] for r in rows if current[r["item"]] != r.get("evidence_sha256")]
    need(not changed, "Evidence changed. Reopen the affected questions before export: " + ", ".join(changed))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("questions", type=Path)
    cli.add_argument("ledger", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = bind(read(regular_file(args.questions)), regular_file(args.ledger))
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
