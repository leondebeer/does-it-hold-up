"""List candidate works from one public ORCID record. Review entries before selecting papers.

The live call sends only the validated identifier to ORCID. Replay stays offline.
Neither mode follows work links, accesses documents or grants permission to use them.
"""
import argparse
from http.client import HTTPException
import json
from pathlib import Path
import stat
from urllib.request import HTTPRedirectHandler, Request, build_opener

from card_data import orcid_url
from check_package import checked_root, pairs, relative
from check_trace import need, regular_file, text
from lookup_claim import normalize


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("Unexpected redirect from the public ORCID API.")


def read_works(url, replay):
    if replay is None:
        request = Request(url, headers={"Accept": "application/json"})
        stream = build_opener(NoRedirect()).open(request, timeout=20)
    else:
        stream = regular_file(replay).open("rb")
    with stream:
        limit = 16 * 1024 * 1024
        raw = stream.read(limit + 1)
    need(len(raw) <= limit, "The ORCID response exceeds 16 MiB.")
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs)


def value(entry, *keys):
    for key in keys + ("value",):
        if entry is None:
            return None
        need(isinstance(entry, dict), "Unexpected ORCID field.")
        entry = entry.get(key)
    need(entry is None or text(entry), "Expected text in the ORCID record.")
    return entry.strip() if entry else None


def self_dois(entry):
    ids = (entry.get("external-ids") or {}).get("external-id", [])
    for item in ids:
        if (item.get("external-id-type", "").casefold() == "doi" and
                item.get("external-id-relationship") == "self"):
            raw = item.get("external-id-value")
            if text(raw):
                try:
                    yield normalize(raw)
                except ValueError:
                    continue  # A malformed DOI must not discard the work.


def candidates(record, identifier):
    need(isinstance(record, dict) and isinstance(record.get("group"), list),
         "Expected the public ORCID works response with a group array.")
    if "path" in record:
        need(record["path"] == f"/{identifier}/works", "Wrong ORCID works path.")
    works = []
    for group in record["group"]:
        items = group.get("work-summary")
        need(isinstance(items, list) and items, "Missing ORCID work summaries.")
        for item in items:
            need(item.get("visibility") == "public", "Only public works are supported.")
            code = item.get("put-code")
            need(type(code) is int and code > 0, "Invalid work put-code.")
            if "path" in item:
                need(item["path"] == f"/{identifier}/work/{code}", "Wrong ORCID work path.")
        # Preserve one candidate per ORCID group, including records without DOIs.
        preferred = max(items, key=lambda item: int(item.get("display-index", 0)))
        title = value(preferred, "title", "title")
        need(title and text(preferred.get("type")), "Missing ORCID work title or type.")
        dois = sorted({doi for entry in [group, *items] for doi in self_dois(entry)})
        works.append(dict(title=title, year=value(preferred, "publication-date", "year"),
                          type=preferred["type"], journal=value(preferred, "journal-title"),
                          doi=dois[0] if len(dois) == 1 else None, dois=dois,
                          put_codes=[item["put-code"] for item in items]))
    return works


def collect(orcid, output, replay=None):
    identifier = orcid_url({"author": "Record owner", "orcid": orcid}).rsplit("/", 1)[1]
    relative(output.name)
    need(output.suffix.lower() == ".json" and stat.S_ISDIR(checked_root(output.parent).st_mode),
         "Use a new .json file in an existing local directory.")
    need(not output.exists() and not output.is_symlink(), "Output already exists.")
    url = f"https://pub.orcid.org/v3.0/{identifier}/works"
    record = read_works(url, replay)
    works = candidates(record, identifier)
    result = dict(orcid=identifier, source=url, mode="replay" if replay else "live",
                  path_verified="path" in record, works=works)
    with output.open("x", encoding="utf-8") as dest:
        json.dump(result, dest, indent=2, ensure_ascii=True)
        dest.write("\n")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("orcid", help="Hyphenated ORCID or https://orcid.org/ URL")
    parser.add_argument("output", type=Path, help="New local .json candidate list")
    parser.add_argument("--from-file", type=Path, help="Replay a saved public /works response offline")
    args = parser.parse_args(argv)
    try:
        result = collect(args.orcid, args.output, args.from_file)
    except (OSError, HTTPException, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    except (TypeError, AttributeError):
        parser.error("Malformed ORCID works response.")
    print(f"{len(result['works'])} candidate works. Verify titles, versions and authorship.")


if __name__ == "__main__":
    main()
