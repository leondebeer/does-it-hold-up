"""Copy approved study files without executing, reformatting or translating them.

The caller vets rights, the actual changes and the access instructions. File
types and a comment sample cannot establish those facts or rule out embedded
data. Keep the private manifest and the independent checks outside this folder.
"""
import json
from pathlib import Path
import re
import shutil
import stat

from check_package import SIGNS, checked_root, pairs, relative, require, sha, text


def package_folder(kind):
    """A first package can include revisions to private scripts."""
    require(kind in ("original", "updated"), "Confirm whether this is an original or updated package")
    return "Replication" if kind == "original" else "Updated replication"


# Only plain source files. A notebook or binary may contain stored results.
COMMENTS = {
    **dict.fromkeys("r rmd qmd py jl sh ps1 pl".split(), r"#"),
    **dict.fromkeys("do ado mata".split(), r"//|/\*|^\s*\*"),
    **dict.fromkeys("sas sps".split(), r"/\*|^\s*\*"),
    **dict.fromkeys("java scala stan cpp c".split(), r"//|/\*"),
    "m": r"%", "sql": r"--|/\*", "nls": r";",
}


def _regular(path):
    info = checked_root(path)
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size,
            "Use nonempty individual regular files without links")


def _read(root, name):
    path = root / name
    _regular(path)
    data = path.read_bytes()
    require(data.strip() and b"\0" not in data, "Expected nonempty text")
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        # Retain the bytes of older scripts even when inspecting legacy comments.
        content = data.decode("cp1252")
    require(not re.search(SIGNS["possible_secret"], content, re.I)
            and not re.search(r"(?i)(?:\b[a-z]:[\\/]|/(?:home|users|volumes)/|~[\\/])", content),
            "Review possible credentials or machine-specific paths before export")
    return data, content


def _script(name):
    relative(name)
    ext = Path(name).suffix[1:].lower()
    require(ext in COMMENTS and not any(part.startswith(".") for part in Path(name).parts),
            "List only approved plain native source files")
    return ext


def _manual(root, rows, seen):
    """Manual review covers contents and rights. Verify the exact approved bytes."""
    files = {}
    for row in rows:
        require(set(row) == {"path", "role", "sha256", "permitted", "approved", "reviewed_by"}
                and row["role"] in ("original", "updated", "input", "support")
                and text(row["reviewed_by"]) and row["permitted"] is True and row["approved"] is True,
                "Record permission, manual approval, reviewer, role and checksum for each file")
        name = row["path"]
        relative(name)
        require(name.casefold() not in seen and not re.search(
            r"(?i)(?:^|/)(?:\.|id_rsa|credentials)|\.(?:key|pem|pfx|lnk|url)$", name),
            "Omit private, duplicate or reserved filenames from the manual file list")
        ext = Path(name).suffix[1:].lower()
        require(ext not in COMMENTS, "List supported source files under scripts")
        path = root / name
        _regular(path)
        require(sha(path) == row["sha256"], "Recheck the changed manual file before export")
        if ext == "ipynb":
            require(row["role"] in ("original", "updated"), "Treat a notebook as study code")
            raw, _ = _read(root, name)
            notebook = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs)
            require(isinstance(notebook, dict) and isinstance(notebook.get("cells"), list)
                    and all(isinstance(cell, dict) for cell in notebook["cells"]),
                    "Use a notebook with a list of cells")
        elif ext in ("md", "txt", "ini", "toml", "yaml", "yml", "json") and row["role"] != "input":
            _read(root, name)
        seen.add(name.casefold())
        files[name] = row["sha256"]
    return files


def write_native(spec, source_dir, destination):
    """Validate the entire allowlist before creating a fresh replication folder."""
    root, dest = Path(source_dir), Path(destination)
    require(stat.S_ISDIR(checked_root(root).st_mode)
            and stat.S_ISDIR(checked_root(dest.parent).st_mode), "Use existing local folders")
    relative(dest.name)
    require(isinstance(spec, dict) and isinstance(spec.get("scripts"), list),
            "Supply a list of native scripts")
    manual = spec.get("manual", [])
    require(isinstance(manual, list) and all(isinstance(item, dict) for item in manual),
            "List manually reviewed files individually")
    code = bool(spec["scripts"]) or any(item.get("role") in ("original", "updated") for item in manual)
    require(set(spec) - {"kind", "manual"} == ({"readme", "scripts"} if code
                                              else {"readme", "scripts", "blocked"}),
            "Specify readme and scripts, with a blocked explanation only when no code is supplied")
    if "kind" in spec:
        require(dest.name == package_folder(spec["kind"]), "Confirm the replication folder name")
    relative(spec["readme"])
    require(Path(spec["readme"]).suffix.lower() == ".md", "Use a Markdown README")
    doc, content = _read(root, spec["readme"])
    if not code:
        require(text(spec["blocked"]) and spec["blocked"] in content,
                "Explain the unavailable scripts in the README")
    files = {"README.md": doc}
    seen = {"readme.md"}
    for item in spec["scripts"]:
        require(isinstance(item, dict) and set(item) in (
            {"original"}, {"original", "updated", "marker"}, {"replaces", "updated", "marker"}),
            "Specify an original or a replacement, with a comment marker for each update")
        # A restricted source must never be copied under another entry.
        if "replaces" in item:
            _script(item["replaces"])
            seen.add(item["replaces"].casefold())
    for item in spec["scripts"]:
        name = item.get("original", item.get("replaces"))
        ext = _script(name)
        original = ""
        if "original" in item:
            require(name.casefold() not in seen, "Repeated source filename")
            seen.add(name.casefold())
            files[name], original = _read(root, name)
        # A restricted original named in 'replaces' is never opened.
        if "updated" in item:
            updated, marker = item["updated"], item["marker"]
            require(_script(updated) == ext and updated.casefold() not in seen,
                    "Use a distinct update filename in the original format")
            seen.add(updated.casefold())
            files[updated], revised = _read(root, updated)
            require(text(marker) and marker not in original and any(
                (start := re.search(COMMENTS[ext], line)) and marker in line[start.start():]
                for line in revised.splitlines()), "Identify the change in a new source comment")
    checked = _manual(root, manual, seen)
    dest.mkdir(mode=0o700)
    for name, data in files.items():
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(data)
    # Permitted datasets can exceed available memory. Never copy the enclosing directory.
    for name, expected in checked.items():
        path = dest / name
        path.parent.mkdir(parents=True, exist_ok=True)
        _regular(root / name)
        with (root / name).open("rb") as source, path.open("xb") as out:
            shutil.copyfileobj(source, out)
        require(sha(path) == expected, "A manually approved file changed during export")
