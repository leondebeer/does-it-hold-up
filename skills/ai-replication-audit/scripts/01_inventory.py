"""Local candidate list from directory metadata only. No file contents are read.

python 01_inventory.py --out NEW_DIRECTORY PAPER_FOLDER [PAPER_FOLDER ...]
Use stable local folders. Keep the inventory private. P001 is the first folder.
Set selected to true only after review. Selection is not permission to run,
send, redistribute, or open restricted data. This script never acts on it.
"""
import json
import os
from pathlib import Path
import stat
import sys


TYPES = {
    "document": "pdf tex doc docx odt md markdown",
    "code": "r rmd qmd do ado mata py ipynb jl m sps sas sql sh nlogo nlogo3d nlogox nlogox3d nls java jar scala ps1 bat cmd",
    "data": "rds rda rdata dta sav por sas7bdat xpt csv tsv xls xlsx parquet feather",
    "archive": "zip gz tgz tar xz bz2 rar 7z",
}
BY_SUFFIX = {"." + ext: kind for kind, exts in TYPES.items() for ext in exts.split()}


def candidate(path):
    if path.stem.casefold().startswith(("readme", "codebook", "license", "instructions")):
        return "documentation"
    if path.name.casefold() in ("requirements.txt", "renv.lock", "environment.yml"):
        return "environment"
    return BY_SUFFIX.get(path.suffix.casefold())


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def local_directory(path):
    # Check each component before entering it, including the user-supplied root.
    if ".." in path.parts or path.anchor.startswith(("//", "\\\\")):
        return False
    if os.name == "nt":
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) not in (2, 3, 5, 6):
            return False
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if linked(info) or not stat.S_ISDIR(info.st_mode):
            return False
    return True


def inventory(pid, root):
    result = dict(id=pid, status="unavailable", errors=0, skipped_links=0, files=[])
    try:
        if not local_directory(root):
            return result
    except (OSError, ValueError):
        return result
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            with os.scandir(directory) as entries:
                for entry in entries:
                    if entry.name.startswith((".", "~$")) or entry.name == "__MACOSX":
                        continue
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except OSError:
                        result["errors"] += 1
                        continue
                    path = Path(entry.path)
                    if linked(info):
                        result["skipped_links"] += 1
                    elif stat.S_ISDIR(info.st_mode):
                        pending.append(path)
                    elif stat.S_ISREG(info.st_mode) and (kind := candidate(path)):
                        result["files"].append(dict(
                            path=path.relative_to(root).as_posix(), kind=kind, selected=False
                        ))
        except OSError:
            result["errors"] += 1
    files = result["files"]
    files.sort(key=lambda item: item["path"])
    for n, item in enumerate(files, 1):
        item["id"] = f"{pid}-F{n:03d}"
    result["status"] = "partial" if result["errors"] else ("candidates" if files else "unmatched")
    return result


def main(args):
    if len(args) < 3 or args[0] != "--out" or not all(args[1:]):
        return 2
    out, *roots = [Path(arg).absolute() for arg in args[1:]]
    if not local_directory(out.parent) or any(out == root or root in out.parents for root in roots):
        return 2
    out.mkdir(mode=0o700, exist_ok=False)
    papers = []
    for n, root in enumerate(roots, 1):
        pid = f"P{n:03d}"
        result = inventory(pid, root)
        if root in roots[:n - 1]:
            result["status"] = "duplicate"
        papers.append(result)
    with (out / "inventory.json").open("x", encoding="utf-8") as stream:
        json.dump({"papers": papers}, stream, indent=2)
        stream.write("\n")
    for paper in papers:
        print(paper["id"], "candidates=", len(paper["files"]),
              "skipped_links=", paper["skipped_links"], "errors=", paper["errors"],
              "needs_review=", int(paper["status"] != "candidates"))
    return int(any(p["status"] != "candidates" for p in papers))


if __name__ == "__main__":
    try:
        code = main(sys.argv[1:])
    except (OSError, ValueError, KeyboardInterrupt):
        code = 2
    if code == 2:
        print("errors=1", file=sys.stderr)
    sys.exit(code)
