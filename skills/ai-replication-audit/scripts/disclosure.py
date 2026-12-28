"""Build a reader copy from the saved review. Never alter the scored ledger."""
from html import unescape
import json
import re
from unicodedata import normalize

from check_package import checked_root, inventory
from check_trace import local_file, need
from read_review import review
from review_server import read_contract


PUNCTUATION = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"',
                             "‐": "-", "‑": "-", "–": "-", "—": "-", "−": "-"})


def saved_papers(root):
    """A saved review in the standard workspace must never fall back to unfiltered output."""
    author = root / "author"
    if not any((author / k).exists() or (author / k).is_symlink()
               for k in ("index.html", "responses.json", "responses.previous.json")):
        return set()
    need((author / "responses.json").is_file(), "Save or restore the author review before exporting")
    source = local_file(root, "author/index.html", ".html")
    return set(read_contract(source.read_bytes())["papers"])


def included(row):
    finding = row.get("assessment", row.get("finding", {})).get("answer")
    edit = row["recommendation"]["answer"]
    if row.get("withheld") or "Disagree" in (finding, edit) or row.get("flag") or row.get("correction", {}).get("state") == "pending":
        return False
    if row.get("required") is False:
        return row["impact"] == "holds" or (row["impact"] == "label" and row.get("autoLog") is True)
    return row["agreed_edit"] or (finding == "Agree" and edit == "No change proposed")


def strings(value):
    if isinstance(value, str):
        plain = normalize("NFC", unescape(value)).translate(PUNCTUATION)
        yield " ".join(plain.replace("**", "").replace("__", "").casefold().split())
    elif isinstance(value, (list, tuple, dict)):
        for child in value.values() if isinstance(value, dict) else value:
            yield from strings(child)


def protected_sentences(values, *, short_edits=False):
    """Protect complete proposals and distinctive sentences, never arbitrary snippets."""
    for text in strings(values):
        whole = text.rstrip(".!?")
        # Short standalone edits such as “Use 21%.” still count. A short sentence
        # inside a longer finding can be generic, such as “It holds.”
        if whole and (len(text) >= 24 or (short_edits and (len(whole) >= 12 or " " in whole))):
            yield whole
        for sentence in re.split(r"""(?<=[.!?])["']?\s+""", text):
            sentence = sentence.strip("\"'").rstrip(".!?")
            if len(sentence) >= 24:
                yield sentence


def private_phrases(pid, allowed, disclosure):
    phrases = set()
    for (paper, key), (current, prior) in disclosure.items():
        if paper == pid:
            phrases.update(prior)
            if key not in allowed:
                phrases.update(current)
    return set(protected_sentences(list(phrases), short_edits=True))


def disclosure_record(source, paper):
    """One review may cover several papers. Protect their text across the collection."""
    disclosure = {}
    doc = review(source, include=True, identity=True, disclosure=disclosure)
    need(paper in doc["papers"], "Unknown paper")
    private = set()
    for pid, result in doc["papers"].items():
        allowed = {row["item"] for row in result["responses"] if included(row)}
        private.update(private_phrases(pid, allowed, disclosure))
    return doc, private


def check_text(private, value):
    text = "\n".join(strings(value))
    need(not any(phrase in text for phrase in private),
         "Review the reader text for copied wording from a withheld item")


def check_package_disclosure(source, paper, package):
    """Scan reader prose, native code and notebook cells before recording the package.

    The errata PDF uses the same approved content as the Markdown. Binary files,
    plots and paraphrases still require inspection by the author.
    """
    _, private = disclosure_record(source, paper)
    if not private:
        return
    checked_root(package)
    for name in inventory(package):
        path = package / name
        check_text(private, name)
        if path.suffix.lower() == ".ipynb":
            notebook = json.loads(path.read_text(encoding="utf-8-sig"))
            need(isinstance(notebook, dict) and isinstance(notebook.get("cells"), list),
                 "Check the structure of the reviewed notebook")
            check_text(private, notebook)
            for cell in notebook["cells"]:
                need(isinstance(cell, dict), "Check each notebook cell")
                value = cell.get("source", [])
                need(isinstance(value, str) or isinstance(value, list) and all(isinstance(x, str) for x in value),
                     "Check the notebook cell text")
                check_text(private, "".join(value) if isinstance(value, list) else value)
            continue
        # Keep large permitted inputs out of memory while catching split lines.
        with path.open("rb") as handle:
            header = handle.read(4096)
            if b"\0" in header or header.startswith(b"%PDF-"):
                continue
            try:
                header.decode("utf-8-sig")
                encoding = "utf-8-sig"
            except UnicodeDecodeError:
                encoding = "cp1252"
        overlap = max(map(len, private))
        tail = ""
        with path.open(encoding=encoding, errors="replace") as handle:
            for chunk in iter(lambda: handle.read(65536), ""):
                normalized = next(strings(tail + chunk))
                check_text(private, normalized)
                tail = normalized[-overlap:] + (" " if chunk[-1].isspace() else "")


def for_readers(entry, record, root, paper_text, *, collection=None):
    """Map every questionnaire item to its evidence before rendering any links."""
    spec = entry["review"]
    need(isinstance(spec, dict) and set(spec) == {"path", "revision", "items"},
         "Supply the saved review path, revision and item map")
    path = local_file(root, spec["path"], ".html")
    local_file(path.parent, "responses.json", ".json")
    pid = entry["id"]
    doc, private = disclosure_record(path, pid)
    paper = doc["papers"][pid]
    need(doc["revision"] == spec["revision"], "Review changed. Reconcile the dashboard first")
    need(entry.get("title") == paper["title"] and entry.get("doi", "") == paper["doi"],
         "Check the review title and DOI")
    rows = {r["item"]: r for r in paper["responses"]}
    items = spec["items"]
    need(isinstance(items, dict) and items.keys() == rows.keys(), "Map every author review item")
    ids = {r["id"] for r in record["occurrences"]}
    mapped, hidden, allowed = set(), set(), set()
    need(all(isinstance(n, dict) and isinstance(n.get("item"), str) for n in entry.get("notes", [])),
         "Link each reviewed note to its item")
    note_ids = {note["item"] for note in entry.get("notes", [])}
    for key, row in rows.items():
        targets = items[key]
        need(isinstance(targets, list) and all(isinstance(t, str) for t in targets)
             and (targets or key in note_ids) and set(targets) <= ids, "Check the occurrence IDs for " + key)
        mapped.update(targets)
        if included(row):
            allowed.add(key)
        else:
            hidden.update(targets)
    need(mapped == ids, "Map every occurrence to its review item")
    from bind_review import check_bound
    check_bound(path, pid, paper["responses"], items)
    # Repeated references to one correction must all follow the same decision.
    for group in record["issues"].values():
        if hidden.intersection(group):
            hidden.update(group)
    notes = []
    for note in entry.get("notes", []):
        key = note.get("item")
        need(key in rows, "Link each reviewed note to its item")
        if key in allowed and not hidden.intersection(items[key]):
            notes.append({k: v for k, v in note.items() if k != "item"})
    reader = {k: record[k] for k in ("paper", "scope", "main_claims")}
    reader["occurrences"] = [r for r in record["occurrences"] if r["id"] not in hidden]
    reader["issues"] = {k: v for k, v in record["issues"].items() if not hidden.intersection(v)}
    # Catch copied sentences. The author still checks paraphrases and attachments.
    clean = {k: v for k, v in entry.items() if k != "review"}
    clean["notes"] = notes
    # The source of an explanation can be an issue with no printed location.
    # Remove the explanation, never the claim or the adjudicated grade.
    clean["claims"] = {}
    bound = any("evidence_sha256" in row for row in rows.values())
    for code, detail in entry["claims"].items():
        checked = dict(detail)
        sources = checked.pop("reason_items", None)
        if bound or sources is not None:
            reasons = checked["reasons"]
            need(isinstance(reasons, list) and isinstance(sources, list) and len(sources) == len(reasons) == 3,
                 "Map the three explanations to the review items in reason_items")
            visible = []
            withheld = []
            for index, (keys, reason) in enumerate(zip(sources, reasons)):
                need(isinstance(keys, list) and all(isinstance(k, str) and k in rows and
                     rows[k]["claim"] == code for k in keys), "Check the sources of each claim explanation")
                approved = all(k in allowed and not hidden.intersection(items[k]) for k in keys)
                if not approved:
                    withheld.append(index)
                visible.append(reason if approved else "See the evidence available for this claim.")
            if withheld:
                checked["withheld"] = withheld
            checked["reasons"] = visible
        clean["claims"][code] = checked
    for row in record["occurrences"]:
        if row["id"] in hidden:
            private.update(protected_sentences([row.get(k) for k in ("why", "belief", "reuse")]))
    if collection is None:
        check_text(private, (clean, paper_text, reader))
    else:
        collection.update(private)
    return clean, reader
