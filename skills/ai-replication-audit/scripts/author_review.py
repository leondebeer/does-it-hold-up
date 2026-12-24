"""Build the private author review from checked excerpts. No grading or survey service."""
import argparse
import base64
import hashlib
import json
import re
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
KEY = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}\Z")
IMPACT = ("holds", "label", "none", "substantial")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def clean_id(key):
    require(isinstance(key, str) and KEY.fullmatch(key) and key not in
            ("prototype", "constructor", "toString", "valueOf"), "Use a short neutral identifier")
    return key


def dump(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")).replace(
        "<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def string(value, optional=False):
    require(isinstance(value, str) and (optional or value.strip()), "Supply reviewed text")
    return value


def blank():
    return dict(issue="", vote="", issueNote="", alternative="", note="", minor=False)


def normalize_impact(card):
    """Only a verified labeling error may be logged without an author decision."""
    previous = card["impact"]
    require(previous != "limited", "Assess the specific claim before replacing a legacy limited rating")
    if previous in ("minor", "negligible"):
        card["impact"] = "none"
    card.setdefault("autoLog", previous == "label")
    require(card["impact"] in IMPACT and type(card["autoLog"]) is bool, "Check impact and autoLog")
    require(not card["autoLog"] or card["impact"] == "label", "Only a verified labeling error can be automatic")
    require(card["impact"] != "label" or card["autoLog"], "A verified labeling error requires no vote")


def check_proposal(card):
    normalize_impact(card)
    require(type(card.get("keep")) is bool and (card["impact"] != "holds" or card["keep"]),
            "A check that holds up has no edit")
    if card["autoLog"]:
        require(card.get("keep") is False, "An automatic entry needs wording")
    if not card["keep"]:
        string(card.get("edit"))


def embedded_image(value, *, png_only=False):
    mime, encoded = string(value).split(",", 1)
    if png_only:
        require(mime == "data:image/png;base64", "Use embedded PNG comparisons")
    else:
        require(mime in ("data:image/jpeg;base64", "data:image/png;base64"), "Use embedded PNG or JPEG")
    raw = base64.b64decode(encoded, validate=True)
    require(raw.startswith(b"\xff\xd8" if "jpeg" in mime else b"\x89PNG\r\n\x1a\n"), "Check image format")
    return value


def comparison(value):
    """Retain only reviewed descriptions and self-contained comparison plots."""
    require(isinstance(value, dict), "Supply a comparison object")
    plots = value.get("images")
    require(isinstance(plots, list) and plots and all(isinstance(p, dict) for p in plots),
            "Supply at least one comparison plot")
    return dict(title=string(value.get("title")), caption=string(value.get("caption")),
                images=[dict(src=embedded_image(plot.get("src"), png_only=True), alt=string(plot.get("alt")))
                        for plot in plots])


def checked_correction(card, spec):
    """Separate what has to be done from its effect on the claim."""
    require(isinstance(spec, dict) and not card["keep"], "Specify the correction kind for each proposal")
    kind = spec.get("kind")
    require(kind in ("text", "label", "table", "figure", "analysis"), "Choose the correction type")
    if card["impact"] == "label":
        require(kind in ("text", "label") and "state" not in spec, "A labeling error needs a simple text or label fix")
    result = {"kind": kind}
    if "target" in spec:
        result["target"] = string(spec["target"])
    needs_work = kind in ("table", "figure", "analysis")
    if not needs_work and "state" not in spec:
        require(not card.get("comparison"), "Summarize the comparison before asking for a decision")
        require(not any(key in spec for key in ("summary","tables","trace","method")), "Give the preview status")
        return result
    require(not card.get("autoLog"), "Review an output change separately from automatic errata")
    state = spec.get("state")
    require(state in ("verified", "reconstruction", "pending"), "Run and verify the proposed correction first")
    result.update(state=state, summary=string(spec.get("summary")), trace=string(spec.get("trace")))
    if state == "pending":
        require(needs_work and not spec.get("tables") and not card.get("comparison"), "Separate missing work from results")
        return result
    result.update(method=string(spec.get("method")), tables=[])
    for t in spec.get("tables", []):
        require(isinstance(t, dict), "Supply titled comparisons")
        rows = t.get("rows")
        require(isinstance(rows, list) and len(rows) >= 2 and isinstance(rows[0],list) and len(rows[0])>=2
                and all(isinstance(row,list) and len(row)==len(rows[0]) and
                all(type(cell) in (int,float,str) for cell in row) for row in rows), "Check comparison rows")
        result["tables"].append(dict(title=string(t.get("title")), rows=rows, note=string(t.get("note",""),True)))
    if kind == "figure":
        require(card.get("comparison"), "Provide the actual revised figure")
    if kind == "table":
        require(result["tables"], "Provide the revised cells")
    require(result["tables"] or card.get("comparison"), "Show the results before asking the author")
    return result


def prepare(spec):
    """Explicit allowlist. Never import the grades, the ledger or arbitrary HTML."""
    require(isinstance(spec, dict) and set(spec) <= {"papers", "images", "date"}, "Check review keys")
    require(isinstance(spec.get("papers"), dict) and spec["papers"], "Supply papers by ID")
    papers, images = {}, {}
    for pid, paper in spec["papers"].items():
        clean_id(pid)
        doc = {field: string(paper[field], optional=field == "doi") for field in ("title", "short", "year", "journal", "doi")}
        claims, cards, sources, subjects = {}, {}, {}, []
        for i, (name, claim) in enumerate(paper["claims"].items(), 1):
            require(name == "C" + str(i), "Order claims from C1")
            claims[name] = dict(statement=string(claim["statement"]))
        for ref, item in paper.get("sources", {}).items():
            clean_id(ref)
            source = {f: string(item[f]) for f in ("label", "quote")}
            if "image" in item:
                key = item["image"]
                require(isinstance(key, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", key), "Check image key")
                if key not in images:
                    images[key] = embedded_image(spec["images"][key])
                require(type(item["page"]) is int and item["page"] > 0 and item["regions"], "Check source page")
                for box in item["regions"]:
                    require(len(box) == 4 and all(type(v) in (int, float) and 0 <= v <= 100 for v in box)
                            and box[2] and box[3] and box[0]+box[2] <= 100.01 and box[1]+box[3] <= 100.01,
                            "Highlight must be on the page")
                source.update(image=key, page=item["page"], regions=item["regions"])
            sources[ref] = source
        numbers = set()
        for k, item in paper["cards"].items():
            clean_id(k)
            x = {field: string(item[field]) for field in (
                "claim", "subject", "topic", "loc", "intro", "why", "finding", "assessment", "impact")}
            for field in ("trace", "context", "reading"):
                x[field] = string(item.get(field, ""), True)
            if "evidence_sha256" in item or "occurrences" in item:
                evidence = string(item.get("evidence_sha256"))
                targets = item.get("occurrences")
                require(re.fullmatch(r"[a-f0-9]{64}", evidence), "Check the evidence fingerprint")
                require(isinstance(targets, list) and all(isinstance(t, str) and t.strip() for t in targets)
                        and len(set(targets)) == len(targets), "Check the mapped occurrences")
                x.update(evidence_sha256=evidence, occurrences=targets)
            if "autoLog" in item:
                x["autoLog"] = item["autoLog"]
            normalize_impact(x)
            require(x["claim"] in claims, "Check claim")
            x["section"] = int(x["claim"][1:])
            x["primary"] = r = item["primary"]
            require(type(r) is int and r in (1, 2, 3), "Choose a primary dimension")
            x["links"] = {t: string(v) for t, v in item["links"].items()}
            require(set(x["links"]) <= {"1", "2", "3"} and str(r) in x["links"], "Explain each relevant dimension")
            x["dims"] = [r] + sorted(int(t) for t in x["links"] if t != str(r))
            x["sources"] = refs = item["sources"]
            require(isinstance(refs, list) and refs and all(s in sources for s in refs), "Link a reviewed passage")
            x["rows"] = rows = item["rows"]
            require(isinstance(rows, list) and len(rows) >= 2 and rows[0] and all(
                isinstance(row, list) and len(row) == len(rows[0]) and
                all(isinstance(cell, (str, int, float)) for cell in row) for row in rows), "Check evidence rows")
            x["keep"] = item.get("keep", x["impact"] == "holds")
            x["edit"] = "" if x["keep"] else string(item.get("edit"))
            check_proposal(x)
            if "comparison" in item:
                x["comparison"] = comparison(item["comparison"])
            if not x["keep"]:
                x["correction"] = checked_correction(x, item.get("correction"))
            require(x["assessment"] != x["edit"], "Separate the assessment from the edit")
            x["number"] = n = str(item.get("number", f"{len(cards)+1:02d}"))
            require(n.isascii() and n.isdigit() and int(n) not in numbers, "Choose distinct item numbers")
            numbers.add(int(n))
            if x["subject"] not in subjects:
                subjects.append(x["subject"])
            x.update(extra="", checks=[], prior=[], sourceList=refs)
            cards[k] = x
        require(claims and set(x["claim"] for x in cards.values()) == set(claims), "Include each main claim")
        order = sorted(cards, key=lambda k: (cards[k]["section"], subjects.index(cards[k]["subject"]), cards[k]["primary"]))
        doc.update(id=pid, claims=claims, cards=cards, sources=sources, subjects=subjects, order=order,
                   prior=[], checks={}, seeds={k: blank() for k in cards})
        papers[pid] = doc
    return papers, images


def contract_for(papers, images):
    """Bind saved decisions to the original claims, evidence and corrections."""
    contract = {"papers": {}}
    for pid, d in papers.items():
        signature = hashlib.sha256(dump([d["doi"], d["claims"], d["cards"], d["sources"],
                                         {x["image"]: hashlib.sha256(images[x["image"]].encode()).hexdigest()
                                          for x in d["sources"].values() if "image" in x}]).encode()).hexdigest()[:24]
        contract["papers"][pid] = dict(version="audit-paper-" + signature, items=d["order"])
    contract["version"] = "audit-review-v4-" + hashlib.sha256(dump(contract).encode()).hexdigest()[:24]
    return contract


def approved_proposal(card, reply):
    """Only votes on a visible, ready proposal can supersede a veto."""
    return (not card["keep"] and card["impact"] not in ("holds", "label") and not card.get("autoLog")
            and card.get("correction", {}).get("state") != "pending"
            and reply.get("issue") == reply.get("vote") == "Agree")


def withheld(card, reply):
    """Reclassifying an objection or accepting just an assessment cannot lift it."""
    if approved_proposal(card, reply):
        return False
    history = card.get("history") or {}
    return bool(history.get("withheld")) or any(
        answer.get(k) in ("Disagree", "Suggest")
        for answer in (reply, history.get("response") or {}) for k in ("issue", "vote"))


def item_text(card):
    """Wording to check for inadvertent copies in reader files."""
    return {s for s in (card.get("finding"), card.get("assessment"), card.get("edit"),
                        card.get("correction", {}).get("summary")) if s}


def protected_text(card, reply):
    """Keep refused wording even through rounds with no proposal."""
    history = card.get("history") or {}
    phrases = set(history.get("withheld_text", []))
    prior = history.get("response") or {}
    if history.get("withheld") or any(prior.get(k) in ("Disagree", "Suggest") for k in ("issue", "vote")):
        phrases.update(s for s in (history.get("finding"), history.get("edit")) if s)
    if approved_proposal(card, reply):
        phrases.difference_update(item_text(card))
    elif withheld(card, reply):
        phrases.update(item_text(card))
    return phrases


def auto_log(card):
    """Recheck the old questionnaire rule at launch and before each export."""
    if not card.get("autoLog") and card["impact"] != "label":
        return False
    checked = dict(card)
    check_proposal(checked)
    checked_correction(checked, checked.get("correction"))
    return checked["impact"] == "label"


def migrate(papers, images, previous):
    """Retain identical answers and keep earlier wording private for changed items."""
    from review_server import load_file, read_contract, review_material
    body = previous.read_bytes()
    spec = read_contract(body)
    require(spec["version"].startswith("audit-review-v4-"), "Reconcile pre-v4 answers manually")
    old, old_images = review_material(body, spec)
    saved = load_file(previous.with_name("responses.json"), spec)["book"]["papers"]
    require(old.keys() <= papers.keys(), "Keep each previously reviewed paper")
    for pid, before in old.items():
        current = papers[pid]
        require(all(before[k] == current[k] for k in ("doi", "title")), "Check the review title and DOI")
        require(before["cards"].keys() <= current["cards"].keys(), "Keep each earlier review item under its ID")
        for key, prior in before["cards"].items():
            card = current["cards"][key]
            claim = card["claim"]
            require(prior["claim"] == claim, "Keep the original link between item and claim")
            reply = saved[pid]["answers"][key]
            unchanged = (card == {k: v for k, v in prior.items() if k != "history"}
                         and before["claims"][claim] == current["claims"][claim]
                         and all(before["sources"][k] == current["sources"][k] for k in card["sources"])
                         and all(old_images[s["image"]] == images[s["image"]]
                                 for s in (current["sources"][k] for k in card["sources"]) if "image" in s))
            if unchanged:
                if "history" in prior:
                    card["history"] = prior["history"]
                current["seeds"][key] = reply
                continue
            # Reopen changed judgments. Never transfer an approval to a revised proposal.
            prior_objection = withheld(prior, reply)
            protected = protected_text(prior, reply)
            if card["impact"] not in ("label", "holds") and reply.get("flag", "").strip():
                prior_objection = True
            if card["edit"] and card["edit"] in protected:
                prior_objection = True
            card["history"] = dict(finding=prior["assessment"], edit=prior["edit"],
                                   response=reply, withheld=prior_objection)
            if protected:
                card["history"]["withheld_text"] = sorted(protected)
            if card["impact"] in ("label", "holds") and reply.get("flag"):
                current["seeds"][key]["flag"] = reply["flag"]


def build(papers, images, date, extension=""):
    for d in papers.values():
        # A migrated review may already carry prepared cards and historical responses.
        for card in d["cards"].values():
            check_proposal(card)
            if "comparison" in card:
                card["comparison"] = comparison(card["comparison"])
            if not card["keep"]:
                card["correction"] = checked_correction(card, card.get("correction"))
    contract = contract_for(papers, images)
    for pid, d in papers.items():
        d["key"] = contract["papers"][pid]["version"]
    css = "\n".join((ASSETS / name).read_text("utf8") for name in ("dashboard.css", "author-review.css"))
    js = (ASSETS / "author-review.js").read_text("utf8")
    template = (ASSETS / "author-review.html").read_text("utf8")
    from html import escape
    from paper_pages import brand
    values = dict(brand=brand(), css=css, js=js, extension=extension, date=escape(string(date)), data=dump(papers),
                  images=dump(images), contract=dump(contract))
    return re.sub(r"@@([a-z]+)@@", lambda match: values[match[1]], template)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--previous", type=Path, help="Carry decisions from a saved review in a separate archived folder")
    args = parser.parse_args()
    spec = json.loads(args.spec.read_text("utf-8-sig"))
    papers, images = prepare(spec)
    if args.previous:
        if args.previous.parent.resolve() == args.output.parent.resolve():
            parser.error("Archive the previous review and its saved answers together first")
        migrate(papers, images, args.previous)
    text = build(papers, images, spec["date"])
    if args.output.suffix.lower() != ".html":
        parser.error("Choose a new HTML file in a private folder")
    if args.output.with_name("responses.json").exists():
        parser.error("Use a fresh folder. The previous answers must stay with their review")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf8") as file:
        file.write(text)
    print(f"Built {len(spec['papers'])} private paper review(s).")


if __name__ == "__main__":
    main()
