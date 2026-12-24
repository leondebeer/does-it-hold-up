"""Inspect a staged bundle and compare two output directories. Never run package code."""
import argparse
import csv
import hashlib
import itertools
import json
import os
import re
import stat
import sys
from decimal import Decimal
from pathlib import Path, PureWindowsPath


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(s):
    return isinstance(s, str) and bool(s.strip())


def strings(values):
    require(isinstance(values, list) and all(map(text, values))
            and len(values) == len(set(values)), "Expected distinct strings")
    return set(values)


def pairs(items):
    require(len(dict(items)) == len(items), "Repeated JSON key")
    return dict(items)


def relative(name):
    require(text(name) and all(p and p == p.strip() and not p.endswith(".")
            and not re.search(r'[\\:*?"<>|\x00-\x1f]', p)
            and not re.fullmatch(r"(?i)(?:con|prn|aux|nul|com\d|lpt\d)(?:\..*)?", p)
            for p in name.split("/")), "Use portable relative paths with forward slashes")


def local(path):
    require(not PureWindowsPath(str(path)).drive.startswith("\\\\"),
            "Use local folders")
    attrs = path.lstat()
    require(not stat.S_ISLNK(attrs.st_mode)
            and not getattr(attrs, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "Links and reparse points cannot be checked")
    return attrs


def checked_root(path):
    """Check every component of the caller's path before reading the target."""
    require(".." not in path.parts and not PureWindowsPath(str(path)).drive.startswith("\\\\")
            and not str(path).startswith("//"), "Use local paths without parent traversal")
    if os.name == "nt":
        import ctypes
        require(not path.drive or path.is_absolute(), "Avoid drive-relative paths")
        drive = path.absolute().anchor
        require(ctypes.windll.kernel32.GetDriveTypeW(drive) in (2, 3, 5, 6),
                "Use a local drive")
    absolute = path.absolute()
    for parent in reversed(absolute.parents):
        require(stat.S_ISDIR(local(parent).st_mode), "Expected local directories")
    return local(absolute)


def inventory(root):
    todo, files = [root], {}
    while todo:
        folder = todo.pop()
        require(stat.S_ISDIR(local(folder).st_mode), "Expected a directory")
        for file in folder.iterdir():
            attrs = local(file)
            name = file.relative_to(root).as_posix()
            relative(name)
            if stat.S_ISDIR(attrs.st_mode):
                todo.append(file)
            else:
                require(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1,
                        "Special files and hard links cannot be checked")
                files[name] = attrs.st_size
    require(len(files) == len({p.casefold() for p in files}), "Ambiguous filenames")
    return dict(sorted(files.items()))


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(2**20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def tolerance(spec):
    require(set(spec) == {"keys", "columns", "absolute", "reason"}
            and text(spec["reason"]) and strings(spec["columns"]) and strings(spec["keys"])
            and set(spec["columns"]).isdisjoint(spec["keys"]),
            "Specify distinct row keys and numeric columns, absolute tolerance and reason")
    eps = Decimal(str(spec["absolute"]))
    require(eps.is_finite() and eps > 0, "Expected a finite positive tolerance")
    return eps


def compare_csv(a, b, spec):
    """Only named columns may vary. Match headers, row order and other fields exactly."""
    eps = tolerance(spec)
    with a.open(encoding="utf-8-sig", newline="") as first, \
            b.open(encoding="utf-8-sig", newline="") as second:
        left, right = csv.reader(first, strict=True), csv.reader(second, strict=True)
        header = next(left, [])
        if (header != next(right, []) or not set(spec["columns"] + spec["keys"]) <= set(header)
                or len(set(header)) != len(header) or not all(map(text, header))):
            return False
        keys = set()
        positions = [header.index(k) for k in spec["keys"]]
        for row, other in itertools.zip_longest(left, right, fillvalue=[]):
            if len(row) != len(header) or len(other) != len(header):
                return False
            key = tuple(row[i] for i in positions)
            if key in keys or not all(map(text, key)):
                return False
            keys.add(key)
            for name, x, y in zip(header, row, other):
                if name in spec["columns"]:
                    u, v = Decimal(x), Decimal(y)
                    if not (u.is_finite() and v.is_finite()) or abs(u - v) > eps:
                        return False
                elif x != y:
                    return False
        return bool(keys)


# Leads for a private review. Do not echo source text or touch input records here.
SIGNS = {
    "local_path": r"""(?:\b[a-z]:[\\/]|/(?:home|users|mnt|volumes|tmp)/|~[\\/]|(?:^|['"/\\])\.\.[\\/]|\\\\\w+\\)""",
    "possible_secret": r"(?:password|api[_-]?key|secret|token)\s*[:=]|BEGIN .*PRIVATE KEY",
    "network": r"https?://|download\.file\s*\(|requests\.(get|post)\(|urlopen\(",
    "install": r"install\.packages\(|\b(?:ssc|pip|conda)\s+install\b",
    "shell": r"\b(?:system2?|subprocess\.\w+|shell|os\.popen)\s*\(",
}


def source_checks(root, name, versions, scripts, note):
    path = root / name
    if path.stat().st_size > 4 * 2**20:
        note("review", "oversize_source", name)
        return
    try:
        code = path.read_text(encoding="utf-8-sig")
    except UnicodeError:
        note("review", "unreadable_source", name)
        return
    for label, pattern in SIGNS.items():
        if name not in scripts and label not in {"possible_secret", "local_path"}:
            continue
        if re.search(pattern, code, re.I | re.M):
            note("review", label, name)
    if name not in scripts:
        return
    if path.suffix.lower() == ".py":
        imports = set(re.findall(r"(?m)^\s*(?:from|import)\s+([a-zA-Z_]\w*)", code))
        imports -= sys.stdlib_module_names | {Path(f).stem for f in scripts}
    elif path.suffix.lower() in (".r", ".rmd", ".qmd"):
        imports = set(re.findall(r"""(?:\b(?:library|require)\(\s*["']?|\b(?=[\w.]+::))([\w.]+)""", code))
        imports -= {"base", "stats", "utils", "methods", "graphics", "grDevices", "datasets"}
    else:
        note("review", "manual_dependency_check", name)
        return
    if imports - set(versions):
        note("review", "undeclared_import", name)


def inspect(plan, package, runs=()):
    require(set(plan) == {"scope", "main_claims", "versions", "entry", "scripts",
                          "support", "inputs", "outputs"}, "Check manifest keys")
    require(text(plan["scope"]) and strings(plan["main_claims"]), "Specify scope and main claims")
    versions, scripts, inputs, outputs = [plan[k] for k in ("versions", "scripts", "inputs", "outputs")]
    require(all(isinstance(v, dict) for v in (versions, scripts, inputs, outputs))
            and versions and all(text(k) and text(v) for k, v in versions.items()),
            "Declare runtime and dependency versions")
    require(all(v in ("bundled", "external") for v in inputs.values()), "Declare input access")
    support = strings(plan["support"])
    names = [*scripts, *inputs, *outputs, *support]
    for name in names:
        relative(name)
    require(len(names) == len({n.casefold() for n in names}), "File roles overlap")
    require(plan["entry"] in scripts, "Specify one entry script")
    seen, todo = set(), {plan["entry"]}
    while todo:
        name = todo.pop()
        require(name in scripts, "Unknown script dependency")
        seen.add(name)
        todo |= strings(scripts[name]) - seen
    used, mapped = set(), set()
    for name, spec in outputs.items():
        require(set(spec) <= {"script", "exhibit", "claims", "inputs", "tolerance", "expected_sha256"}
                and spec["script"] in seen and text(spec["exhibit"]) and strings(spec["claims"]),
                "Map every output to a reachable script, exhibit and claims")
        mapped.update(spec["claims"])
        used |= strings(spec["inputs"])
        if "expected_sha256" in spec:
            expected = spec["expected_sha256"]
            require("tolerance" not in spec and isinstance(expected, str)
                    and re.fullmatch(r"[a-f0-9]{64}", expected),
                    "Use a verified output checksum only for an exact comparison")
        if "tolerance" in spec:
            require(name.lower().endswith(".csv"), "Tolerances require CSV")
            tolerance(spec["tolerance"])
    require(mapped == set(plan["main_claims"]) and used <= inputs.keys(),
            "Check main claims and output input lists")
    roots = [package, *runs]
    for root in roots:
        require(stat.S_ISDIR(checked_root(root).st_mode), "Expected a directory")
    for x, y in itertools.combinations([p.resolve() for p in roots], 2):
        require(not x.is_relative_to(y) and not y.is_relative_to(x),
                "Package and both run roots must be separate")
    findings = []

    def note(level, rule, name):
        findings.append(dict(level=level, rule=rule, file=name))

    files = inventory(package)
    external = {k for k, v in inputs.items() if v == "external"}
    allowed = set(scripts) | support | (inputs.keys() - external)
    if not any(p.lower() in ("readme", "readme.md", "readme.txt") for p in support):
        note("block", "missing_readme", "")
    for name in sorted((inputs.keys() - used) | (scripts.keys() - seen)):
        note("review", "orphan", name)
    for name in sorted(allowed - files.keys()):
        note("block", "missing", name)
    hashes = {}
    for name, size in files.items():
        if name not in allowed:
            note("block", "external_in_bundle" if name in external else "unlisted", name)
        elif re.search(r"(?i)(?:^|/)(?:\.|id_rsa|credentials)|\.(?:key|pem|pfx)$", name):
            note("review", "inspect_private_file", name)
        elif not size:
            note("block", "empty", name)
        else:
            hashes[name] = sha(package / name)
            if name in scripts or (name in support and Path(name).suffix.lower() in
                                   {"", ".md", ".txt", ".yaml", ".yml", ".json", ".toml"}):
                source_checks(package, name, versions, scripts, note)
    comparisons = {}
    if runs:
        first, second = runs
        for i, root in enumerate(runs, 1):
            sizes = inventory(root)
            for name in sorted(sizes.keys() - outputs.keys()):
                note("review", f"unexpected_run_{i}", name)
            for name in sorted(outputs):
                if not sizes.get(name):
                    note("block", f"absent_or_empty_run_{i}", name)
                    continue
                actual = sha(root / name)
                comparisons.setdefault(name, {})[f"sha256_run_{i}"] = actual
                if actual != outputs[name].get("expected_sha256", actual):
                    note("block", f"differs_from_audit_run_{i}", name)
        for name, row in comparisons.items():
            if len(row) < 2:
                continue
            match = row["sha256_run_1"] == row["sha256_run_2"]
            row["byte_equal"] = match
            if "tolerance" in outputs[name]:
                try:
                    match = compare_csv(first / name, second / name, outputs[name]["tolerance"])
                except (csv.Error, ArithmeticError, UnicodeError):
                    match = False
                row["within_tolerance"] = match
            if not match:
                note("block", "output_mismatch", name)
    status = ("blocked" if any(f["level"] == "block" for f in findings) else
              "review" if findings else "runs_agree" if runs else "preflight")
    return dict(status=status, scope=plan["scope"], external=sorted(external),
                inventory=files, sha256=hashes, outputs=comparisons, findings=findings)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("manifest", type=Path)
    cli.add_argument("package", type=Path)
    cli.add_argument("--runs", type=Path, nargs=2, metavar=("FIRST", "SECOND"))
    args = cli.parse_args()
    try:
        m = checked_root(args.manifest)
        require(stat.S_ISREG(m.st_mode) and m.st_nlink == 1, "Use a regular, unlinked manifest")
        data = args.manifest.read_bytes()
        result = inspect(json.loads(data.decode("utf-8-sig"), object_pairs_hook=pairs),
                         args.package, args.runs or ())
        result["manifest_sha256"] = hashlib.sha256(data).hexdigest()
    except (KeyError, TypeError, OSError, ArithmeticError, RecursionError,
            UnicodeError, json.JSONDecodeError) as error:
        result = dict(status="blocked", error=type(error).__name__)
    except ValueError as error:
        result = dict(status="blocked", error=str(error))
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit({"blocked": 2, "review": 1}.get(result["status"], 0))
