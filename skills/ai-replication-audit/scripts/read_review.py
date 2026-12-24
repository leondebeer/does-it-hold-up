"""Read an author's saved decisions without exporting drafts or computing a grade."""
import argparse
import json
from pathlib import Path

from author_review import auto_log, item_text, protected_text, withheld
from review_server import decision_revision, load_file, read_contract, review_material


def decision(response, question, detail):
    choice = response[question]
    if not choice:
        return {"answer": "Open"}
    if choice == "Suggest":
        text = response.get(detail, "")
        if not text.strip():
            return {"answer": "Draft"}
        return {"answer": "Suggest", "text": text}
    return {"answer": choice}


def earlier_answers(card, saved):
    """Keep old replies separate from decisions on current errata wording."""
    records = []
    history = card.get("history") or {}
    prior = history.get("response") or {}
    original = None
    for answer in (prior, saved):
        if not answer:
            continue
        previous = {}
        for name, key, detail in (("assessment", "issue", "issueNote"),
                                  ("recommendation", "vote", "alternative")):
            if answer.get(key):
                choice = decision(answer, key, detail)
                if choice["answer"] != "Draft":
                    previous[name] = choice
        if answer.get("note"):
            previous["comment"] = answer["note"]
        if answer.get("minor"):
            previous["too_minor"] = True
        if not previous or previous in records:
            continue
        records.append(previous)
        if answer is prior:
            original = previous
    if original:
        original.update({k: history[k] for k in ("finding", "edit") if history.get(k)})
    return records


IMPACT_LABEL = {"holds": "Holds up", "label": "Labeling error", "none": "Minor issue",
                "substantial": "Major issue", "minor": "Minor issue", "negligible": "Minor issue"}


def errata_entries(paper, rows, answers):
    entries = []
    for row in rows:
        key = row["item"]
        card = paper["cards"][key]
        if card["impact"] not in ("none", "minor", "negligible", "label") or card["keep"] or not card.get("edit"):
            continue
        logged = auto_log(card)
        entry = dict(row, loc=card.get("loc", ""), finding=card.get("finding", ""), edit=card["edit"],
                     impact_label=IMPACT_LABEL[card["impact"]])
        assessment = row.get("assessment", row.get("finding"))
        choices = (assessment["answer"], row["recommendation"]["answer"])
        if logged and (row.get("withheld") or row.get("flag")):
            status = "Withheld"
        elif logged:
            status = "Logged only"
        elif card.get("correction", {}).get("state") == "pending":
            status = "Awaiting analysis"
        elif row["agreed_edit"]:
            status = "Agreed privately"
        elif "Disagree" in choices:
            status = "Disagree on assessment" if choices[0] == "Disagree" else "Correction declined"
        elif "Suggest" in choices:
            status = "Alternative offered"
        else:
            status = "Pending"
        entry.update(status=status, assessment=assessment)
        history = earlier_answers(card, answers[key] if logged else None)
        if history:
            entry["earlier_answers"] = history
        entries.append(entry)
    return dict(title=paper["title"], doi=paper["doi"], entries=entries)


def review(html, only=None, include=False, errata=False, *, identity=False, disclosure=None):
    include = include or errata
    body = html.read_bytes()
    spec = read_contract(body)
    flags_enabled = spec["version"].startswith("audit-review-v4-")
    conditional = flags_enabled or spec["version"].startswith("audit-review-v3-")
    doc = load_file(html.with_name("responses.json"), spec)
    papers, _ = review_material(body, spec)
    if only and only not in spec["papers"]:
        raise ValueError("Unknown paper")
    out = dict(revision=decision_revision(doc), papers={})
    if errata:
        out["notice"] = ("Private draft of informal errata. Logging does not imply author agreement. "
                         "No publication or journal submission is authorized.")
    for pid, d in spec["papers"].items():
        if only and only != pid:
            continue
        answers = doc["book"]["papers"][pid]["answers"]
        counts = dict(items=0, answered=0, agreed_edits=0, open=0)
        if flags_enabled:
            counts.update(informational=0, flags=0)
        out["papers"][pid] = counts
        rows = []
        for key in d["items"]:
            card = papers[pid]["cards"][key]
            reply = answers[key]
            logged = auto_log(card)
            if disclosure is not None:
                # Private text for the output checker only. Never put it in response rows.
                disclosure[pid, key] = (item_text(card), protected_text(card, reply))
            if include:
                row = dict(item=key, number=card["number"], claim=card["claim"], topic=card["topic"],
                           impact=card["impact"])
                if "evidence_sha256" in card:
                    row.update(evidence_sha256=card["evidence_sha256"], occurrences=card["occurrences"])
                if conditional:
                    row.update(assessment_text=card["assessment"])
                if "autoLog" in card or logged:
                    row.update(autoLog=logged, impact_label=IMPACT_LABEL[card["impact"]])
                row["dimensions"] = ["R" + str(i) for i in sorted(card.get("dims", []))]
                if "correction" in card:
                    row["correction"] = {key: value for key,value in card["correction"].items() if key!="tables"}
                rows.append(row)
            if flags_enabled and (card["impact"] == "holds" or logged):
                # A prior objection blocks disclosure even though no vote is requested.
                flag = reply.get("flag", "")
                counts["informational"] += 1
                counts["flags"] += int(bool(flag.strip()))
                if include:
                    if withheld(card, reply):
                        row["withheld"] = True
                    if logged:
                        row.update(edit=card["edit"], recommendation={"answer": "Logged only"})
                    else:
                        row.update(recommendation={"answer": "No change proposed"})
                    row.update(required=False, complete=False, agreed_edit=False, flag=flag if flag.strip() else "",
                               assessment={"answer": "No response needed"})
                continue
            counts["items"] += 1
            finding = decision(reply, "issue", "issueNote")
            edit = decision(reply, "vote", "alternative")
            valid = finding["answer"] not in ("Open", "Draft")
            if conditional:
                if card["keep"]:
                    edit = {"answer": "No change proposed"}
                    complete = valid
                elif card.get("correction",{}).get("state") == "pending":
                    edit = {"answer": "Awaiting analysis"}
                    complete = valid
                elif not valid:
                    edit = {"answer": "Awaiting assessment"}
                    complete = False
                elif finding["answer"] == "Disagree":
                    edit = {"answer": "Skipped"}
                    complete = True
                elif finding["answer"] == "Suggest" and edit["answer"] == "Open":
                    edit = {"answer": "Optional"}
                    complete = True
                else:
                    complete = edit["answer"] not in ("Open", "Draft")
            else:
                complete = valid and edit["answer"] not in ("Open", "Draft")
            approved = not card["keep"] and finding["answer"] == edit["answer"] == "Agree"
            counts["answered" if complete else "open"] += 1
            counts["agreed_edits"] += int(approved)
            if include:
                row.update(recommendation=edit, agreed_edit=approved)
                if card["keep"] and withheld(card, reply):
                    row["withheld"] = True
                if conditional:
                    row.update(assessment=finding, complete=complete)
                else:
                    row["finding"] = finding
                if flags_enabled:
                    row["required"] = True
                if reply["note"]:
                    row["earlier_comment"] = reply["note"]
                if reply["minor"]:
                    row["earlier_author_view"] = "Too minor to warrant an edit."
        if errata:
            out["papers"][pid] = errata_entries(papers[pid], rows, answers)
        elif include:
            counts["responses"] = rows
            if identity:
                counts["doi"] = papers[pid]["doi"]
                counts["title"] = papers[pid]["title"]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--paper", help="Limit to one paper ID")
    parser.add_argument("--details", action="store_true", help="Include active decisions, flags and private author wording")
    parser.add_argument("--errata", action="store_true", help="List labeling errors and minor errata privately, including disputed wording")
    args = parser.parse_args()
    print(json.dumps(review(args.html, args.paper, args.details, args.errata), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
