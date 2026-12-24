"""Bind reviewed attachments to the same frozen questionnaire as the report.

The private receipt is a consistency check. It does not establish permissions
or substitute for reading the revised scripts, tables and prose.
"""
import hashlib
import json

from check_package import checked_root, inventory, require, sha
from check_trace import digest, read, regular_file
from review_server import decision_digest, decision_revision, load_file, read_contract


def checksum(path):
    return sha(regular_file(path))


def snapshot(source):
    html = regular_file(source).read_bytes()
    doc = load_file(regular_file(source.with_name("responses.json")), read_contract(html))
    return dict(questionnaire=hashlib.sha256(html).hexdigest(), answers=decision_digest(doc))


def receipt(source, frozen, package, paper, revision, kind, ids, *, as_of=None, save=False):
    """Recompute the full file list, including scripts and files added after export."""
    checked_root(package)
    files = {name: checksum(package / name) for name in inventory(package)}
    record = dict(paper=paper, revision=revision, kind=kind, items=sorted(ids), files=files,
                  as_of=as_of, **frozen)
    path = source.with_name("export-" + digest(record) + ".json")
    require(snapshot(source) == frozen, "The review changed during export. Rebuild from the saved answers.")
    if save:
        # A subsequent vote must not erase the reviewed version of the answers.
        archive = source.with_name(f"decisions-{revision}-{frozen['answers']}.json")
        spec = read_contract(regular_file(source).read_bytes())
        if not archive.exists():
            doc = load_file(regular_file(source.with_name("responses.json")), spec)
            require(decision_revision(doc) == revision and decision_digest(doc) == frozen["answers"],
                    "Review changed before archiving the decisions")
            with archive.open("x", encoding="utf-8") as f:
                json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
        saved = load_file(regular_file(archive), spec)
        require(decision_revision(saved) == revision and decision_digest(saved) == frozen["answers"],
                "Check the archived decisions for this export")
    if save and not path.exists():
        with path.open("x", encoding="utf-8") as f:
            json.dump(record, f, sort_keys=True, indent=2)
    require(path.is_file() and read(regular_file(path)) == record,
            "Missing or stale export receipt. Rebuild the paper from the current review in a fresh folder.")


def reviewed_scripts(replication, ids):
    """Map analytical edits to accepted items. Keep technical repairs in the private record."""
    from check_package import strings, text
    result = dict(replication)
    for group in ("scripts", "manual"):
        if group not in result:
            continue
        require(isinstance(result[group], list), "List the replication files individually")
        files = []
        for item in result[group]:
            require(isinstance(item, dict), "Use one record per replication file")
            clean = dict(item)
            revised = "updated" in clean if group == "scripts" else clean.get("role") == "updated"
            if revised:
                if "technical" in clean:
                    repair = clean.pop("technical")
                    require("items" not in clean and isinstance(repair, dict)
                            and set(repair) == {"kind", "reason", "approved"}
                            and repair["kind"] in ("path", "environment")
                            and text(repair["reason"]) and repair["approved"] is True,
                            "Confirm a path or environment repair that leaves study results unchanged")
                else:
                    items = strings(clean.pop("items", []))
                    require(items and items <= ids,
                            "Map each revised script to the accepted review items it implements")
            files.append(clean)
        result[group] = files
    return result
