"""Render the reviewed, local paper pages and scorecard from the same records."""
import base64
from collections import Counter
import csv
from hashlib import sha256
from html import escape as h
from io import StringIO
from datetime import date
from pathlib import Path
import re
from urllib.parse import quote

from card_data import (LABELS, MATERIALS_PREFIX, QUESTIONS, SCOPE_NOTE, TOOL_LABEL, TOOL_URL,
                       assessment_counts, check, masthead, materials, public_labels, scorecard_groups)
from check_trace import need, text
from native_package import package_folder

ASSETS = Path(__file__).resolve().parents[1] / "assets"
COLUMNS = "".join(f"<span>{label}</span>" for label in LABELS)


def handoff_links(entry):
    folder = package_folder(entry.get("package_kind", "updated"))
    return {folder + "/README.md": folder, "Errata.pdf": "Errata PDF"}


def uri(data, mime):
    return "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")


def anchor(key):
    return "paper-" + sha256(key.encode()).hexdigest()[:16]


def external(url, label):
    return f'<a href="{h(url)}" rel="noopener noreferrer" target="_blank">{h(label)} ↗</a>'


def brand():
    return f"""<a class="toolHome" href="{h(TOOL_URL)}" rel="noopener noreferrer" target="_blank"><strong><img src="{uri((ASSETS / 'venn.png').read_bytes(), 'image/png')}" class="venn" width="37" height="35" alt="">Does It Hold Up?</strong></a>"""


def header(data):
    from card_data import orcid_url

    label = masthead(data)
    link = orcid_url(data)
    if data.get("author"):
        name = "<b>" + h(data["author"]) + "</b>"
        if link:
            name = f'<a class="authorLink" href="{h(link)}" rel="noopener noreferrer" target="_blank">{name}</a>'
        label = h(label[:-len(data["author"])]) + name
    return f"""<header>{brand()}
    <span class="byline">{label}</span></header>"""


def materials_link(data):
    source = materials(data)
    if not source:
        return ""
    name, url = source
    return (f'<a class="auditRepo" href="{h(url)}" rel="noopener noreferrer" target="_blank">'
            f'<span class="materialsLabel">{MATERIALS_PREFIX}<strong>{h(name)}</strong>:</span>'
            f'<span class="materialsAddress">{h(url[8:])} ↗</span></a>')


def footer(target, label, *, pilot=False, link=""):
    notice = "<div>External pilot · No author review</div>" if pilot else ""
    if target:
        link = f'<a href="#{target}">{h(label)}</a>'
    logo = uri((ASSETS / "pbd.png").read_bytes(), "image/png")
    return f"""<footer><div>{link}{notice}<div>{TOOL_LABEL}
    {external(TOOL_URL, TOOL_URL[8:])}</div></div>
    <img class="brand" src="{logo}" alt="Popular by Design"></footer>"""


def questions():
    fields = '<i aria-hidden="true"></i>'.join(
        f"<span><strong>{k}</strong> {q}</span>" for k, q in zip(LABELS, QUESTIONS))
    return f'<div class="qWrap" role="region" aria-label="The three checks" tabindex="0"><div class="threeQ">{fields}</div></div>'


def guide():
    return '<p class="methodLink"><a href="#method">How to read the checks</a></p>'


def tone(category):
    if category in ("Reproduced", "Robust", "Supported"):
        return "confirmed"
    if category in ("Sensitive", "Qualified", "Robust with qualifications"):
        return "limited"
    if category in ("Not reproduced", "Unstable", "Unsupported"):
        return "changed"
    return "unresolved"


def verdict(value):
    """Always name the result. Colour only reinforces its meaning."""
    category = re.sub(r"^\d+ ", "", value)
    return f'<b class="verdict {tone(category)}">{h(value)}</b>'


def cells(columns):
    return "".join(f'<span class="avg"><small>{label}</small>{"".join(verdict(v) for v in values)}</span>'
                   for label, values in zip(LABELS, columns, strict=True))


def claim_links(page):
    links = []
    for i, claim in enumerate(page["items"], 1):
        label = h(f"Claim {i} · " + claim["name"])
        links.append(f'<a class="claimLink" href="#{claim["target"]}" title="{label}" aria-label="{label}">{i}</a>')
    return '<span class="claimLinks">' + "".join(links) + "</span>"


def row(lead, columns, css):
    return f'<div class="chartRow {css}">{lead}<div class="quad">{cells(columns)}</div></div>'


def group(summary, *, expandable=False):
    css = "aggregate" if summary["label"] == "All papers" else "band solo"
    label = f'<strong>{h(summary["label"])}</strong>'
    if expandable:
        label = f"""<div class="soloLabel"><button type="button" class="soloToggle" id="soloHeading"
        aria-controls="soloList" aria-expanded="true">{label}
        <svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true">
        <path d="M2.5 5.5L8 11l5.5-5.5" fill="none" stroke="currentColor" stroke-width="2"
        stroke-linecap="round" stroke-linejoin="round"/></svg></button>
        <span class="recentHint"></span></div>"""
    lead = f'<div class="groupName">{label}</div>'
    return row(lead, summary["cells"], "groupRow " + css)


def headlines(summaries):
    headings = [f'<h1 class="replicationHeadline">{h(s["headline"])}</h1>' for s in summaries]
    if len(headings) == 1:
        return headings[0]
    return f'<div class="aggregate">{headings[0]}</div><div class="soloKey">{headings[1]}</div>'


def paper_row(page, i):
    p = page["paper"]
    journal = h(page["entry"].get("journal", ""))
    lead = f"""<div class="paperName"><span class="journal">
    <small title="{journal}">{h(p.get("abbrev", ""))}</small><span class="paperYear">{h(p["year"])}</span></span>
    <div><a class="paperLink" href="#{page["id"]}">{h(p["name"])}</a><span class="paperMeta">{claim_links(page)}</span></div></div>"""
    return row(lead, assessment_counts(p["claims"]), "paperRow" + (" older" if i >= 5 else ""))


def controls(n, mixed, *, pilot=False):
    options = []
    if mixed:
        options.append(("Papers", "scope", [("all", "All papers"), ("solo", "Solo only")]))
    if n > 5 and not pilot:
        options.append(("Solo titles", "limit", [("all", "All"), ("top", "Most recent")]))
    options.append(("Spacing", "spacing", [("compact", "Compact"), ("roomy", "Roomy")]))
    fields = []
    for head, key, choices in options:
        buttons = "".join(f'<button type="button" data-{key}="{v}" aria-pressed="{str(j == 0).lower()}">{label}</button>'
                          for j, (v, label) in enumerate(choices))
        kind = ' class="scopeSwitch"' if key == 'scope' else ''
        fields.append(f'<fieldset{kind}><legend>{head}</legend><div class="choices">{buttons}</div></fieldset>')

    def icon(path):
        return ('<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" '
                'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" '
                'stroke-linecap="round">' + path + '</svg>')

    png = icon('<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m4 18 5-5 3 3 4-5 5 6"/>')
    html = icon('<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20M6 6.5h.2M9 6.5h.2"/>')
    print_icon = icon('<path d="M6 9V3h12v6M6 17H3V9h18v8h-3M6 14h12v7H6zM17 11.5h.8"/>')
    return f"""<aside class="settings" aria-label="Scorecard options">
    <details class="disclosure"><summary aria-label="Display and downloads">
    {icon('<path d="M4 7h5m4 0h7M4 17h9m4 0h3"/><circle cx="11" cy="7" r="2"/><circle cx="15" cy="17" r="2"/>')}
    <span>Display and downloads</span></summary>
    <div class="panel"><h2>Display</h2>{"".join(fields)}
    <h2 class="downloadHeading">Downloads</h2>
    <div class="output"><a href="scorecard.png" download id="png">{png}PNG image</a>
    <button type="button" id="save">{html}Interactive HTML</button>
    <button type="button" id="print">{print_icon}Print / PDF</button>
    <span id="size" hidden>Use the most recent titles for a shorter PNG.</span></div></div>
    </details></aside>"""


def banner(data, heading, copy="", meta=""):
    # The intersecting lines echo the project's three-circle mark. They encode no scores.
    rings = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="{ink}"/>'
                    for x, y, ink in ((137, 154, "#7cdacb"), (251, 154, "#f6c685"), (194, 63, "#afc7ff"))
                    for r in range(74, 109, 5))
    stamp = date.fromisoformat(data["date"]).strftime("%d %b %Y").lstrip("0")
    return f"""<div class="overview"><div>{heading}{copy}
    <div class="auditDate">{meta}Audit dated <time datetime="{h(data["date"])}">{stamp}</time></div></div>
    <svg aria-hidden="true" viewBox="0 0 390 240" fill="none">{rings}</svg></div>"""


def overview(data, summaries, focus):
    copy = ""
    if focus:
        title = focus["entry"].get("lead") or focus["items"][0]["name"]
        intro = focus["entry"].get("intro")
        if intro and intro != title:
            copy = f'<p>{h(intro)}</p>'
        heading = f'<h1>{h(title)}</h1>'
        meta = h(summaries[0]["headline"]) + " · "
    else:
        heading = headlines(summaries)
        meta = ""
    return banner(data, heading, copy, meta)


def tally(rows):
    """Count only the verdicts readers can see, once per claim and dimension."""
    labels = [public_labels(c) for paper, _ in rows for c in paper["claims"]]
    counts = [Counter(map(tone, values)) for values in zip(*labels, strict=True)]
    totals = sum(counts, Counter())
    columns = (("confirmed", "Clear"), ("limited", "Qualified"),
               ("changed", "Not upheld"), ("unresolved", "No verdict"))
    heads = "".join(f'<th scope="col" class="{key}"><span class="verdict {key}">{title}</span>'
                    f'<strong>{totals[key]}</strong></th>' for key, title in columns)
    lines = []
    for label, question, values in zip(LABELS, QUESTIONS, counts, strict=True):
        bar = "".join(f'<i class="{key}" style="flex:{values[key]}"></i>'
                      for key, _ in columns if values[key])
        cells = "".join(f'<td class="{key if values[key] else "zero"}">{values[key]}</td>'
                        for key, _ in columns)
        lines.append(f'<tr><th scope="row">{label}<small>{question}</small>'
                     f'<span class="strip" aria-hidden="true">{bar}</span></th>{cells}</tr>')
    return f"""<table class="tally" aria-label="Check counts by assessment">
    <thead><tr><th scope="col"><span class="checkTotal">{sum(totals.values())} checks</span>
    <small>Three per claim</small></th>{heads}</tr></thead>
    <tbody>{"".join(lines)}</tbody></table>"""


def front_page(data, rows):
    visible, summaries = scorecard_groups(data, rows)
    pilot = data.get("review") == "external-pilot"
    title = f'<p>{h(summaries[0]["headline"])}</p>'
    chart = tally(rows)
    if len(summaries) == 2:
        title = f'<div class="aggregate">{title}</div><div class="soloKey"><p>{h(summaries[1]["headline"])}</p></div>'
        chart = f'<div class="aggregate">{chart}</div><div class="soloKey">{tally(visible)}</div>'
    disclosure = "External pilot · No author review" if pilot else "The author selects which findings and corrections appear."
    return f"""<section id="overview" class="view" data-name="Audit overview">
    {banner(data, "<h1>Audit overview</h1>", title)}
    <section class="summaryTable">{chart}
    <div class="paperBar"><p>A sensitive estimate can still be reported accurately.</p>
    <a class="claimLink" href="#scorecard">View scorecard</a></div></section>
    <details class="scope key"><summary>What the colours mean</summary>
    <p>Green indicates a reproduced estimate, a robust result or a supported interpretation.
    Blue marks a qualification or sensitivity to an analytical choice. A qualified interpretation has support within a narrower scope.
    Maroon indicates that the estimate did not reproduce, the result was unstable or the interpretation lacked support.
    Grey covers missing evidence, older records without a classification and withheld judgments.</p></details>
    <p class="disclosureNote">{disclosure}</p>
    {footer("", "", pilot=pilot, link=materials_link(data))}</section>"""


def single_claim(page):
    entry, item, paper = page["entry"], page["items"][0], page["paper"]
    rows = "".join(
        f'<div class="check"><div><strong>{label}</strong><small>{q}</small></div>'
        f'{verdict(value)}<p>{h(reason)}</p></div>'
        for label, q, value, reason in zip(LABELS, QUESTIONS, item["assessments"], item["reasons"], strict=True))
    return f"""<section class="chart"><div class="paperBar">
    <div><a class="paperLink" href="#{page['id']}">{h(paper['name'])}</a>
    <span>{h(paper["year"])} · Solo-authored</span></div>
    <a class="claimLink" href="#{item['target']}">Open claim and evidence</a></div>
    <div class="threeQ">{rows}</div></section>"""


def scorecard(data, rows, pages):
    pilot = data.get("review") == "external-pilot"
    _, summaries = scorecard_groups(data, rows)
    averages = "".join(group(s, expandable=bool(pages) and s["label"] == "Solo-authored")
                       for s in summaries)
    details = ""
    hint = "Each main claim counts once per check."
    focus = pages[0] if not pilot and len(rows) == len(pages) == 1 and len(pages[0]["items"]) == 1 else None
    if pages and not focus:
        hint += " The numbers under a paper title open the evidence for individual claims."
        papers = "".join(paper_row(page, i) for i, page in enumerate(pages))
        if pilot:
            details = '<div class="sectionHead"><h2>Selected papers</h2></div>' + papers
        else:
            details = f'<div id="soloList" role="group" aria-labelledby="soloHeading">{papers}</div>'
    if focus:
        chart = single_claim(focus)
    else:
        chart = f"""{questions()}<p class="replicationRule">{SCOPE_NOTE}</p>
        <section class="chart"><div class="chartRow chartHead"><h2>Assessments by claim</h2>
        <div class="quad">{COLUMNS}</div></div>{averages}{details}</section>"""
    return f"""<section id="scorecard" class="view" hidden>
    <nav><a href="#overview">← Audit overview</a></nav>
    {overview(data, summaries, focus)}
    {chart}
    <div class="reading"><details class="scope"><summary>What the audit covered</summary>
    <p>{hint} {h(data["scope"])}</p></details>{guide()}</div>
    <p class="disclosureNote">{SCOPE_NOTE if focus else ""} {"External pilot · No author review" if pilot else "The author selects which findings and corrections appear."}</p>
    {footer("", "", pilot=pilot, link=materials_link(data))}</section>"""


def estimate_table(table, target):
    check(table, ("caption", "columns", "rows"), ("note",))
    need("note" not in table or text(table["note"]), "Explain the units and uncertainty.")
    columns, rows = table["columns"], table["rows"]
    need(text(table["caption"]) and isinstance(columns, list) and columns
         and all(map(text, columns)) and isinstance(rows, list) and rows, "Supply labeled estimates.")
    buf = StringIO(newline="")
    writer = csv.writer(buf)
    markup = []
    for i, row in enumerate([columns, *rows]):
        need(isinstance(row, list) and len(row) == len(columns)
             and all(type(x) in (str, int, float) for x in row), "Check estimate table cells.")
        def cell(value):
            s = str(value)
            # Export reviewed text as text, including spreadsheet formula prefixes.
            if s.lstrip().startswith(("=", "+", "-", "@")) and not re.fullmatch(r"[+-]?\d+(\.\d+)?", s):
                return "'" + s
            return s
        writer.writerow([cell(x) for x in row])
        tag = "th" if i == 0 else "td"
        markup.append("<tr>" + "".join(f"<{tag}>{h(str(x))}</{tag}>" for x in row) + "</tr>")
    data = uri(buf.getvalue().encode("utf-8-sig"), "text/csv")
    return f"""<details class="estimates"><summary>Estimates and uncertainty</summary><div class="data">
    <table><caption>{h(table['caption'])}</caption><thead>{markup[0]}</thead><tbody>{"".join(markup[1:])}</tbody></table></div>
    <p class="small">{h(table.get("note",""))}</p><a download="{target}.csv" href="{data}">Download estimates (CSV)</a></details>"""


def result(item, link, flags):
    key = item["target"]
    values = item["assessments"]
    proof = "".join(f'<div><dt>{label} <b>{v}</b></dt><dd>{h(reason)}</dd></div>'
                    for label, v, reason in zip(LABELS, values, item["reasons"], strict=True))
    info = f'<span class="finding">{h(item["description"])}</span>' if item.get("description") else ""
    extra = ""
    if item.get("quote"):
        extra += ('<details class="excerpt"><summary>Original wording</summary><blockquote>'
                  + h(item["quote"]) + '</blockquote></details>')
    if "estimates" in item:
        extra += estimate_table(item["estimates"], key)
    return f"""<section class="item" id="{key}"><details class="result">
    <summary><span class="openicon" aria-hidden="true"></span>
    <span class="copy"><span class="line"><strong>{h(item["name"])}</strong></span>{info}</span>
    <span class="letters">{cells([[value] for value in values])}</span></summary>
    <div class="proof"><dl>{proof}</dl>
    <div class="sources"><span>{h(item.get('location', ''))}</span><span><a href="{link}">Evidence report</a>
    <a href="#{key}">Link to result</a></span></div>{extra}</div></details>{flags}</section>"""


def issues(page):
    """Link each affected result to the verified, grouped correction or unresolved check."""
    record = page["record"]
    flags = {item["code"]: [] for item in page["items"]}
    blocks = []
    groups = {}
    for row in record.get("occurrences", []):
        kind = row["status"]
        if kind == "correction":
            groups.setdefault((kind, row["issue"] or row["id"]), []).append(row)
    for i, ((kind, _), rows) in enumerate(groups.items()):
        key = f'{page["id"]}-issue-{i+1}'
        label = "Correction"
        title = h(rows[0]["location"])
        for code in {code for r in rows for code in r["claims"]}:
            flags[code].append(f'<a class="flag" href="#{key}">{label} · {title} ↓</a>')
        body = []
        for row in rows:
            line = f'<p>{h(row["why"])}</p>'
            if len(rows) > 1:
                line = f'<p class="loc">{h(row["location"])}</p>' + line
            if kind == "correction":
                line += f"""<div class="diff"><span>Published <b>{h(row['printed'])}</b></span>→
                <span>Corrected <b>{h(row['maintained'])}</b></span></div>
                <p>{h(row['belief'])}</p><p>{h(row['reuse'])}</p>"""
            body.append(line)
        blocks.append(f'<div class="repair" id="{key}" tabindex="-1"><h3>{label} · {title}</h3>{"".join(body)}</div>')
    auto = {code: len(links) for code, links in flags.items()}
    for note in page["entry"].get("notes", []):
        check(note, ("title", "body", "location", "codes"), ("more",))
        codes = note["codes"]
        need(isinstance(codes, list) and all(text(v) for k, v in note.items() if k != "codes")
             and all(text(code) and code in flags for code in codes) and len(set(codes)) == len(codes),
             "Link each note to the affected main results.")
        key = f'{page["id"]}-issue-{len(blocks)+1}'
        title = h(note["title"])
        for code in codes:
            flags[code].append(f'<a class="flag" href="#{key}">{title} ↓</a>')
        more = ('<details><summary>Details</summary><p>' + h(note["more"]) + '</p></details>'
                if note.get("more") else "")
        blocks.append(f'<div class="repair" id="{key}" tabindex="-1"><h3>{title}</h3>'
                      f'<p class="loc">{h(note["location"])}</p><p>{h(note["body"])}</p>{more}</div>')
    for code, links in flags.items():
        if len(links) > 1:
            n, m = auto[code], len(links) - auto[code]
            labels = [f"{n} correction{'s' if n > 1 else ''}"] if n else []
            if m:
                labels.append(f"{m} note{'s' if m > 1 else ''}")
            flags[code] = ['<details class="related"><summary>' + " · ".join(labels)
                           + '</summary>' + "".join(links) + '</details>']
    if not blocks:
        return flags, ""
    return flags, ('<section class="repairs"><h2>Corrections and open questions</h2>'
                   + "".join(blocks) + "</section>")


def paper_page(page, pages, data):
    p, entry = page["paper"], page["entry"]
    target, link = page["id"], h(quote(entry["report"]))
    select, directory = "", ""
    if len(pages) > 1:
        options = "".join(f'<option value="{q["id"]}"{" selected" if q is page else ""}>'
                          f'{h(q["paper"]["year"] + " · " + q["paper"]["name"])}</option>' for q in pages)
        select = f'<select aria-label="Switch paper">{options}</select>'
        directory = "papers"
    pilot = data.get("review") == "external-pilot"
    headline = entry.get("lead", "")
    title = entry.get("title", p["name"])
    source = ""
    if entry.get("doi"):
        doi = entry["doi"]
        need(re.fullmatch(r"10\.\d{4,9}/[^\s?#]+", doi), "Use a DOI without an address prefix.")
        source = external("https://doi.org/" + quote(doi, safe="/();:.-_"), "Published paper")
    publication = " · ".join(h(v) for v in (entry.get("journal", p.get("abbrev")), p["year"]) if v)
    intro = entry.get("intro", p.get("finding") or p.get("flag", ""))
    lead = f'<div><h2>Research questions</h2><p>{h(headline)}</p></div>' if headline and headline != title else ""
    if intro and intro != headline:
        lead += f'<div><h2>Main findings</h2><p>{h(intro)}</p></div>'
    if lead:
        lead = f'<section class="profileIntro">{lead}</section>'
    setting = f'<p class="setting">{h(entry["setting"])}</p>' if entry.get("setting") else ""
    flags, repairs = issues(page)
    results = "".join(result(item, link, "".join(flags[item["code"]])) for item in page["items"])
    expand = '<button type="button" class="expand">Expand all</button>' if len(page["items"]) > 1 else ""
    evidence = f'<a href="{link}">Full evidence report</a>'
    if entry.get("handoff"):
        for path, label in handoff_links(entry).items():
            evidence += f' <a href="{h(quote(entry["handoff"] + "/" + path))}">{label}</a>'
    if entry.get("package"):
        evidence += f' <a href="{h(quote(entry["package"]))}">Replication package</a>'
    note = "".join(f"<p>{h(p[k])}</p>" for k in ("flag", "finding")
                   if p.get(k) and p[k] != intro and p[k] != entry.get("setting"))
    count = "Selected claims" if pilot else "Main claims"
    heading = ("Selected result" if pilot else "Main result") + ("s" if len(page["items"]) > 1 else "")
    return f"""<article id="{target}" class="view" data-name="{h(p['name'])}" hidden>
    <nav><a href="#scorecard">← Scorecard</a>{select}</nav>
    <h1 class="paperTitle">{h(title)}</h1>
    <div class="publication"><span>{publication}</span>{source}</div>{lead}{setting}
    <div class="listTop"><div><h2>{heading}</h2>{expand}</div><div class="heads" aria-hidden="true">{COLUMNS}</div></div>
    <div class="stats band" {"hidden" if len(page["items"]) == 1 else ""}><span class="count">{count}</span>
    <div class="letters" aria-label="{count}">{cells(assessment_counts(p["claims"]))}</div></div>
    {results}{questions()}{guide()}{repairs}
    <details class="scope"><summary>What the audit covered</summary>
    <p>{h(entry.get("scope", data["scope"]))} · Protocol version · {h(data['version'])}</p><p>{h(entry['roles'])}</p>
    {note}</details>
    <div class="tools">{evidence}</div>
    {footer(directory, "Selected papers →" if pilot else "All solo papers →", pilot=pilot)}</article>"""


def catalogue(pages, *, pilot=False):
    rows = []
    for page in pages:
        p, e, key = page["paper"], page["entry"], page["id"]
        desc = e.get("intro") or p.get("finding") or p.get("flag") or ""
        issues_link = ""
        if e.get("notes") or page["record"].get("issues"):
            issues_link = f'<a href="#{key}-issue-1">Corrections and open questions</a>'
        rows.append(f"""<li><div><a class="paperLink" href="#{key}">{h(p['name'])}</a>
        <span>{p["year"]} {h(p.get("abbrev",""))}</span></div><p>{h(desc)}</p>
        <div class="tools">{issues_link}
        <a href="{h(quote(e['report']))}">Full evidence report</a></div></li>""")
    return f"""<section id="papers" class="view" hidden><nav><a href="#scorecard">← Scorecard</a></nav>
    <h1>{"Selected papers" if pilot else "All solo papers"}</h1><ol>{"".join(rows)}</ol>{footer("", "", pilot=pilot)}</section>"""
