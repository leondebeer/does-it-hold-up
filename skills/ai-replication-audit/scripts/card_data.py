"""The small, reviewed scorecard extract shared by the PNG and the dashboard."""
from collections import Counter
from datetime import date
import re
from urllib.parse import unquote, urlsplit

from check_trace import need
from score_points import ASSESSMENTS, DIMENSIONS, assessments, check_ids, score

LABELS = ("Reproducibility", "Robustness", "Rigor")
QUESTIONS = ("Can the original estimates be recovered?",
             "Is the result stable across analyses?",
             "Do the conclusions follow?")
TOOL_URL = "https://github.com/leondebeer/does-it-hold-up"
TOOL_LABEL = "Get the audit tool to see if your research holds up:"
MATERIALS_PREFIX = "Errata and updated replication materials for "
SCOPE_NOTE = "Each check describes the evidence for a claim. A sensitive estimate can be reported accurately."


def public_labels(claim):
    labels = assessments(claim)
    hidden = claim.get("withheld", [])
    need(isinstance(hidden, list) and all(d in DIMENSIONS for d in hidden),
         "Identify the checks with withheld explanations")
    return ["Withheld" if dim in hidden else value
            for dim, value in zip(DIMENSIONS, labels, strict=True)]


def assessment_counts(claims):
    """Count claims within each check. Never average or rank distinct judgments."""
    columns = zip(*(public_labels(c) for c in claims), strict=True)
    cells = []
    for dim, column in zip(DIMENSIONS, columns, strict=True):
        counts = Counter(column)
        order = (*ASSESSMENTS[dim], "Undetermined", "Not classified", "Withheld")
        cells.append([f"{counts[v]} {v}" if len(column) > 1 else v for v in order if counts[v]])
    return cells


def check(value, required, optional=()):
    need(isinstance(value, dict) and set(required) <= value.keys() <= set(required) | set(optional),
         "Unexpected or missing fields. Use a separate, reviewed extract.")


def clean(label):
    need(isinstance(label, str) and label.strip() and label.isprintable()
         and not re.search(r"[/\\@]|(?:file|https?):", label, re.I),
         "Use single-line labels without addresses or paths.")
    check_public_text(label)
    return label.strip()


_LOCAL_SUFFIXES = (
    "localhost", "local", "localdomain", "lan", "home", "internal", "intranet",
    "private", "corp", "arpa", "onion", "test", "invalid", "example",
    "localtest.me", "lvh.me", "nip.io", "sslip.io",
)
_TOKEN = re.compile(
    r"(?<![a-z0-9])(?:"
    r"(?:github_pat_|gh[pousr]_|sk_(?:live|test)_|sk-(?:proj|svcacct)-|xox[baprs]-)[a-z0-9_-]{8,}|"
    r"sk-[a-z0-9]{20,}|(?-i:(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[\w-]{30,})|"
    r"eyJ[a-z0-9_-]+\.[a-z0-9_-]+\.[a-z0-9_-]+|"
    r"(?:access[-_ ]?token|private[-_ ]?token|api[-_ ]?key|token|password|x-amz-signature)\s*=\s*\S+|"
    r"bearer\s+[a-z0-9._~-]{12,})", re.IGNORECASE,
)
_SECRET_PATH = re.compile(
    r"(?<![a-z0-9])(?:"
    r"(?:key|signed)(?=[/;:,\s])|"
    r"(?:(?:api|access|private)[-_]?key|(?:access|refresh|auth|private|download|security)?[-_]?token|"
    r"secret|password|passwd|auth|authorization|bearer|session(?:id)?|jsessionid|"
    r"credentials?|signature|sig|jwt|view[-_]?only|x[-_](?:amz|goog)[-_]\w+)"
    r"(?=[/;:,\s_-]))",
    re.IGNORECASE,
)


def check_public_text(value):
    need(not _TOKEN.search(value), "Remove private credentials from the scorecard before exporting.")


def _public_materials_url(url):
    """Inspect the original address offline. Only the author can verify public access."""
    if (not isinstance(url, str) or not url.startswith("https://") or not url.isprintable()
            or re.search(r"""[\\\s<>"'?#]|%(?![0-9a-fA-F]{2})""", url)):
        return False
    try:
        parts = urlsplit(url)
        # Require a DNS name. This also excludes numeric, shortened and IPv6 IP literals.
        host, colon, port = parts.netloc.partition(":")
        if colon and not (re.fullmatch(r"[0-9]{1,5}", port) and 1 <= int(port) <= 65535):
            return False
        host = host.encode("idna").decode("ascii").lower()
        labels = host.split(".")
        if (_TOKEN.search(host) or len(host) > 253 or len(labels) < 2
                or not re.fullmatch(r"[a-z]{2,}|xn--[a-z0-9-]+", labels[-1])
                or not all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s) for s in labels)
                or any(host == s or host.endswith("." + s) for s in _LOCAL_SUFFIXES)):
            return False
        # Inspect nested escapes without rewriting the link printed in either format.
        path = parts.path
        for _ in range(4):
            if not re.search(r"%[0-9a-fA-F]{2}", path):
                return (path.isprintable() and not re.search(r'[\\<>"?#=]|://|:[^/:@]*@', path)
                        and not _SECRET_PATH.search(path) and not _TOKEN.search(path))
            path = unquote(path, errors="strict")
    except ValueError:
        # URL, IDNA and UTF-8 parser errors can contain a private address.
        return False
    return False


def materials(data):
    """Use the author's approved link and spelling. Never infer a site or surname."""
    if "materials_url" not in data:
        return None
    url = data["materials_url"]
    need(_public_materials_url(url),
         "Use a stable public HTTPS materials link without credentials, tokens, queries or fragments.")
    need(isinstance(data.get("author"), str) and data["author"].strip(),
         "Supply the author name with the materials link.")
    return clean(data.get("materials_name", data["author"])), url


def orcid_url(data):
    """Validate the optional author identifier locally and use only the ORCID host."""
    if "orcid" not in data:
        return None
    need(isinstance(data.get("author"), str) and data["author"].strip(),
         "Supply an author name when including an ORCID.")
    value = data["orcid"]
    need(isinstance(value, str), "Supply the ORCID as text.")
    identifier = value.removeprefix("https://orcid.org/")
    need(re.fullmatch(r"(?:[0-9]{4}-){3}[0-9]{3}[0-9X]", identifier),
         "Use a hyphenated ORCID or its https://orcid.org/ URL.")
    # ISO 7064 MOD 11-2. The last character is X when the check value is ten.
    total = 0
    for digit in identifier.replace("-", "")[:-1]:
        total = (total + int(digit)) * 2
    need(identifier[-1] == "0123456789X"[(1 - total) % 11], "Invalid ORCID check digit.")
    return "https://orcid.org/" + identifier


def masthead(data):
    kind = "A good-faith AI self-audit"
    scope = data["scope"].casefold()
    if data.get("review") == "external-pilot":
        kind = "External pilot of selected results"
    elif scope.startswith("includes historical work with unverified independent review."):
        kind = "Audit including earlier work · Review unverified"
    elif scope.startswith("fictional"):
        kind = "Fictional example"
    elif scope.startswith("external"):
        kind = "External AI-assisted review"
    return kind + (" for " + data["author"] if data.get("author") else "")


def groups(rows, *, solo=False):
    """Partition the verified papers before any limit on which titles appear."""
    individual = [row for row in rows if row[0]["authorship"] == "solo"]
    if solo:
        need(individual, "No solo papers available for this view.")
        return individual, []
    return individual, [row for row in rows if row[0]["authorship"] == "coauthored"]


def paper_rows(data, rows, *, solo=False):
    """Only an explicitly external pilot can display selected joint studies."""
    if data.get("review") == "external-pilot":
        need(not solo, "A selected external pilot has no solo-author view.")
        return rows, []
    return groups(rows, solo=solo)


def _display_group(rows, label):
    """Expose only pooled counts for joint work, never joint titles or claim order."""
    claims = [c for paper, _ in rows for c in paper["claims"]]
    unit = "solo paper" if label == "Solo-authored" else "paper"
    papers = f"{len(rows)} {unit}" + ("s" if len(rows) != 1 else "")
    noun = "selected claim" if label == "Selected claims" else "claim"
    prep = "across" if len(rows) > 1 else "in"
    title = f"{len(claims)} {noun}{'s' if len(claims) != 1 else ''} {prep} {papers}"
    return dict(label=label, cells=assessment_counts(claims), headline=title, count=len(claims))


def scorecard_groups(data, rows, *, solo=False):
    """Summarize the active scope before limiting the list of individual titles."""
    visible, joint = paper_rows(data, rows, solo=solo)
    summaries = [_display_group(rows, "All papers")] if joint else []
    if visible:
        label = "Selected claims" if data.get("review") == "external-pilot" else "Solo-authored"
        summaries.append(_display_group(visible, label))
    return visible, summaries


def checked(data):
    check(data, ("scope", "version", "date", "papers"),
          ("author", "orcid", "review", "materials_name", "materials_url"))
    if "review" in data:
        need(data["review"] == "external-pilot" and isinstance(data["scope"], str)
             and data["scope"].casefold().startswith("external"),
             "An external pilot requires an explicit external scope.")
    orcid_url(data)
    materials(data)
    date.fromisoformat(data["date"])
    for k in ("scope", "version", "author", "materials_name"):
        if k in data:
            clean(data[k])
    need(isinstance(data["papers"], list) and data["papers"], "No papers supplied.")
    rows = []
    for i, p in enumerate(data["papers"]):
        check(p, ("name", "year", "claims"), ("flag", "finding", "authorship", "abbrev"))
        for k in ("name", "abbrev", "flag", "finding"):
            if k in p:
                clean(p[k])
        need(isinstance(p["year"], str) and re.fullmatch(r"\d{4}[a-z]?", p["year"]),
             "Use a four-digit year with an optional lowercase suffix.")
        need(p.get("authorship") in ("solo", "coauthored"),
             "Identify each paper as solo or coauthored before displaying any titles.")
        need(isinstance(p["claims"], list), "Supply a list of main results.")
        for c in p["claims"]:
            check(c, ("code", "points", "main"), ("marks", "assessments", "withheld"))
            need(c["main"] is True, "Supply all main results only.")
        summary = score(dict(p, id=str(i)))
        for claim in p["claims"]:
            public_labels(claim)
        rows.append((p, summary))
    check_ids([{"id": p["year"] + " " + p["name"]} for p, _ in rows], "id")
    return sorted(rows, key=lambda item: item[0]["year"], reverse=True)
