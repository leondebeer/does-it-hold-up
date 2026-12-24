"""Offline DOI lookup. Read vetted claim summaries, never execute paper code."""
import argparse
import json
from pathlib import Path
import re
from urllib.parse import unquote


def normalize(value):
    value = re.sub(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)", "", value.strip(), flags=re.I)
    value = unquote(value).casefold()
    if not re.fullmatch(r"10\.\d{4,9}/\S+", value):
        raise ValueError("Supply a DOI or a doi.org URL.")
    return value


def lookup(index, doi, claim=None):
    key = normalize(doi)
    index = Path(index).resolve(strict=True)
    data = json.loads(index.read_text(encoding="utf-8-sig"))
    if key not in data["papers"]:
        raise ValueError("No record for that DOI in this index. This gives no verdict on the paper.")
    row = data["papers"][key]
    rel = row["claims"]
    if not re.fullmatch(r"(?:Audit|Papers)/[A-Za-z0-9_-]+/claims\.json", rel):
        raise ValueError("Expected a paper-local claims file.")
    path = (index.parent / rel).resolve(strict=True)
    if not path.is_relative_to(index.parent):
        raise ValueError("Claim record is outside the audit.")
    paper = json.loads(path.read_text(encoding="utf-8-sig"))
    if normalize(paper["doi"]) != key or paper["title"] != row["title"]:
        raise ValueError("Check the DOI and title against the index.")
    items = paper["claims"]
    if not items or len({r["id"].casefold() for r in items}) != len(items):
        raise ValueError("Expected distinct claim records.")
    if claim:
        items = [r for r in items if claim.casefold() in
                 (r["id"].casefold(), r["id"].rsplit("-", 1)[-1].casefold())]
        if len(items) != 1:
            raise ValueError("No unique match. Omit the claim ID to list all claims.")
    for r in items:
        if not all(r.get(field) for field in ("claim", "supported_use", "limits", "locations")):
            raise ValueError("Incomplete citation guidance.")
    return dict(paper, claims=items, index_entry=row)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("index", type=Path, help="Path to doi-index.json")
    p.add_argument("doi")
    p.add_argument("claim", nargs="?", help="Optional claim ID from the matching paper")
    args = p.parse_args()
    try:
        result = lookup(args.index, args.doi, args.claim)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        p.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
