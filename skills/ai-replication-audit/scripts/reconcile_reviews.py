"""Compare two private reviews of a frozen plan. Exit 1 if a third review is needed."""
import argparse
import json
from pathlib import Path

from check_designs import adjacent_design, specific
from check_record import compare, token
from check_trace import digest, distinct, need, read, regular_file, text
from score_points import DIMENSIONS, check_assessment, check_point

SEVERITIES = ("Major issue", "Minor issue", "Labeling error")


def finding(key, row, issue, expected, replacement=False):
    """Compare the judgment, keeping the evidence separately for each reviewer."""
    field = "severity" if issue else "points"
    fields = {field, "interpretation"}
    if not issue and isinstance(row, dict) and "assessment" in row:
        fields.add("assessment")
    if not replacement:
        fields.add("evidence")
    if issue:
        fields.add("affects")
        if isinstance(row, dict) and row.get("affects") == []:
            fields.add("scope_reason")
    need(isinstance(row, dict) and set(row) == fields, f"{key} requires {sorted(fields)}")
    need(text(row["interpretation"]) and (replacement or text(row["evidence"])),
         f"Missing interpretation or evidence for {key}")
    value = row[field]
    result = {field: value, "interpretation": row["interpretation"]}
    if issue:
        need(value in SEVERITIES, f"Unknown severity for {key}")
        if row["affects"] == []:
            need(value != "Major issue" and specific(row["scope_reason"]),
                 f"Map {key} to the affected judgments or explain why no main claim is affected")
            result.update(affects=[], scope_reason=row["scope_reason"])
        else:
            affected = distinct(row["affects"])
            need(affected <= expected, f"Unknown claim or check affected by {key}")
            result["affects"] = sorted(affected)
    else:
        check_point(value, key, allow_open=not replacement)
        if "assessment" in fields:
            check_assessment(key.rsplit("/", 1)[1], row["assessment"], value)
            result["assessment"] = row["assessment"]
    return result


def resolve(key, decision, options, issue, expected):
    need(isinstance(decision, dict), f"Expected a decision for {key}")
    choice = decision.get("disposition")
    fields = {"disposition", "reason", "evidence"}
    if choice == "revise":
        fields.add("replacement")
    need(set(decision) == fields and text(decision["reason"]) and text(decision["evidence"]),
         f"Check decision, reason and evidence for {key}")
    if choice == "revise":
        return finding(key, decision["replacement"], issue, expected, replacement=True)
    if choice == "open" or (issue and choice == "dismiss"):
        return None
    need(choice in ("first", "second") and options[choice] is not None,
         f"Invalid disposition or absent finding for {key}")
    return options[choice]


def reconcile(plan, first, second, third=None, *, design, checks):
    need(plan["scope"] == "main" and text(plan["paper"]), "Expected a main-claim plan")
    claims = distinct(plan["main_claims"])
    expected = {f"{token(c)}/{d}" for c in claims for d in DIMENSIONS}
    frozen = digest(plan)
    compare(plan, checks)
    returned = digest(checks)
    need(design and design["paper"] == plan["paper"], "Review incomplete. Restore the design evidence.")
    reviews = [first, second]
    reviewers = []
    for review in reviews + ([] if third is None else [third]):
        need(review["paper"] == plan["paper"] and review["plan_sha256"] == frozen,
             "Check paper and use plan_sha256 from check_record.py freeze plan.json (review_inputs), not the design digest")
        reviewers.append(token(review["reviewer"]))
    distinct([name.casefold() for name in reviewers])

    rows = []
    for review in reviews:
        need(review.get("checks_sha256") == returned,
             "Both reviewers must use the current checks.json. Revisit any changed evidence.")
        need(review.get("trace_sha256") == design["trace_sha256"],
             "Both reviewers must use the current design trace")
        need(specific(review.get("missing_test")),
             "Identify the most consequential missing test or explain why none is needed")
        judgments, issues = review["judgments"], review["issues"]
        need(isinstance(judgments, dict) and judgments.keys() == expected,
             "Cover every frozen claim and dimension exactly once")
        need(isinstance(issues, dict), "Supply an issue map, even if empty")
        concerns = {"issue/" + token(k): v for k, v in issues.items()}
        need(expected.isdisjoint(concerns), "Issue key collides with a judgment")
        rows.append({**judgments, **concerns})

    pair = digest(reviews)
    decisions = {}
    if third is not None:
        need(third["reviews_sha256"] == pair, "Changed or reordered first reviews")
        decisions = third["decisions"]
        need(isinstance(decisions, dict), "Supply a decision map")

    items, disputes, unresolved = {}, [], {}
    for key in sorted(rows[0].keys() | rows[1].keys()):
        issue = key not in expected
        options = {side: finding(key, row[key], issue, expected) if key in row else None
                   for side, row in zip(("first", "second"), rows)}
        decision, final = None, None
        if options["first"] == options["second"]:
            decision, final = {"disposition": "agree"}, options["first"]
        else:
            disputes.append(key)
            if key in decisions:
                decision = decisions[key]
                final = resolve(key, decision, options, issue, expected)
                if issue and decision["disposition"] == "open":
                    # Either reviewer may have identified an affected judgment.
                    for option in options.values():
                        if option:
                            for target in option["affects"]:
                                unresolved.setdefault(target, set()).add(key)
        items[key] = dict(first=rows[0].get(key), second=rows[1].get(key),
                          decision=decision, final=final)
        if key in design["open_judgments"]:
            need(final is None or final["points"] is None,
                 f"Keep {key} open until the decisive check is resolved")

    if third is not None:
        need(disputes, "No disputes require a third review")
        need(decisions.keys() == set(disputes),
             "Decide every disagreement and only disagreements")
    for target, keys in unresolved.items():
        items[target].update(final=None, open_issues=sorted(keys))
    pending = sorted(key for key in expected
                     if items[key]["final"] is None or items[key]["final"]["points"] is None)
    return dict(private=True, paper=plan["paper"], plan_sha256=frozen, reviewers=reviewers,
                reviews_sha256=pair, disputes=disputes, items=items,
                checks_sha256=returned, trace_sha256=design["trace_sha256"], open_judgments=pending,
                missing_tests={r["reviewer"]: r["missing_test"] for r in reviews},
                needs_third=bool(disputes and third is None))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "first", "second", "--third"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--previous-design", type=Path, help="Previous revision's trace-plan.json")
    args = parser.parse_args()
    try:
        files = [read(regular_file(p)) for p in (args.plan, args.first, args.second, args.third) if p]
        need(all(isinstance(f, dict) for f in files), "Expected JSON objects")
        design = adjacent_design(args.plan.parent, files[0], args.previous_design)
        report = reconcile(*files, design=design,
                           checks=read(regular_file(args.plan.with_name("checks.json"))))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    return int(report["needs_third"])


if __name__ == "__main__":
    raise SystemExit(main())
