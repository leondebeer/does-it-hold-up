"""Render a private, publication-only Journal from an existing review extract."""
import argparse
from collections import Counter
from datetime import date
from html import escape as h
from pathlib import Path
import re
from urllib.parse import urlsplit

from check_trace import distinct, need, read, regular_file
from paper_pages import ASSETS, brand, footer, tone, uri


LABELS = {"Supported": "Supported as written", "Qualified": "Supported with qualifications",
          "Unsupported": "Unsupported", "Undetermined": "Open"}


def counts(paper):
    """Count each distinct claim once. Reproduction and robustness remain open."""
    if paper["claims"]:
        distinct([c["code"] for c in paper["claims"]])
    result = Counter()
    for claim in paper["claims"]:
        marks = claim["assessments"]
        need(len(marks) == 3 and marks[:2] == ["Undetermined", "Undetermined"] and marks[2] in LABELS,
             "Use a publication-only assessment for each claim. Use dashboard.py for a full audit.")
        result[marks[2]] += 1
    return result


FLAG = '<svg viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M4 18V3m0 1c5-4 7 3 13-1v9c-6 4-8-3-13 1"/></svg>'
# The outline of the blue check continues past its filled half.
TICK = 'M2 10.5 4.6 8 8.2 11.6 15.7 3.6 18.3 6.1 8.3 16.6Z'
SYMBOLS = {
    'Supported': f'<path fill="currentColor" d="{TICK}"/>',
    'Qualified': f'<path fill="none" stroke="currentColor" stroke-linejoin="round" stroke-width="1.4" d="{TICK}"/><path fill="currentColor" d="M2 10.5 4.6 8 8.2 11.6 10.4 9.2 13 11.7 8.3 16.6Z"/>',
    'Unsupported': '<path d="M4.4 4.4 15.6 15.6M15.6 4.4 4.4 15.6" fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="2.8"/>'
}


def sign(status):
    if status not in SYMBOLS:
        return ""
    return f'<svg class="sign" aria-hidden="true" viewBox="0 0 20 20">{SYMBOLS[status]}</svg>'


def scores(status):
    parts = []
    for key, label in (("Supported", "as written"), ("Qualified", "with qualifications"),
                       ("Undetermined", "open"), ("Unsupported", "unsupported")):
        if not status[key] and key != "Unsupported":
            continue
        total = f" of {status.total()}" if not parts and status[key] else ""
        zero = "" if status[key] else " zero"
        parts.append(f'<span class="verdict {tone(key)}{zero}">{sign(key)}{status[key]}{total} {label}</span>')
    return "".join(parts)


def article(p, number, status, folder):
    pid = p["id"]
    r = p["ref"]
    citation = f'{h(r["first"])} <em>{h(r["journal"])}</em>{h(r["last"])}'
    if r.get("doi"):
        url = urlsplit(r["doi"])
        need(url.scheme == "https" and url.hostname, "Use an HTTPS citation link.")
        link = h(r["doi"])
        citation += f' <a class="doi" target="_blank" rel="noopener noreferrer" href="{link}">{link}</a>'
    pdf = f"Internal/{pid}/article.pdf"
    available = (folder / pdf).is_file()
    if available:
        regular_file(folder / pdf)
    open_pdf = f'<a href="{pdf}" target="_blank" rel="noopener">Open PDF</a>' if available else ""

    def source(where):
        page = re.search(r"[0-9]+", where)
        if not available or not page:
            return h(where)
        return f'<a class="source" href="{pdf}#page={page[0]}" target="_blank" rel="noopener">PDF {h(where)}</a>'

    badge = f'<span class="verify">{FLAG}Worth clarifying</span>' if p["flags"] else ""
    flagclass = " figures" if badge else ""
    qual = " qualified" if status["Qualified"] else ""
    if status:
        score = scores(status)
    else:
        qual = " unscored"
        score = f'<span class="verdict unresolved">{h(p["kind"])} · Unscored</span>'
    details = ''
    for c in p['claims']:
        target = c['assessments'][2]
        label = LABELS[target]
        details += f"""<div class="claim"><div><h3>{h(c['title'])}</h3><b class="verdict {tone(target)}">{sign(target)}{h(label)}</b></div>
        <div><p>{h(c['reason'])}</p>{source(c['pp'])} · <span class="small">{h(c['source'])}</span></div></div>"""
    flags = ''.join(f"""<div class="follow"><h3>{h(t['title'])}</h3><p>{h(t['text'])}</p>{source(t['pp'])}</div>""" for t in p['flags'])
    if p['claims']:
        evidence = f"""<p class="sample">{h(p['sample'])}</p>
        {details}
        <div class="note"><h3>How the authors qualify the finding</h3><p>{h(p['caveat'])}</p>{source(p['pp'])}</div>
        <div class="note future"><h3>What the authors propose for future research</h3><p>{h(p['future'])}</p>{source(p['future_pp'])}</div>
        <div class="note"><h3>What can be checked in the paper</h3><p>{h(p['check'])}</p>{source(p['where'])}</div>
        <details class="scope aux"><summary>Additional checks suggested by the review</summary><p>{h(p['follow'])}</p></details>"""
    else:
        evidence = f"""<p class="sample">{h(p['kind'])} · No claims were scored for this publication.</p>
        <div class="note"><h3>Scope of the argument</h3><p>{h(p['caveat'])}</p>{source(p['pp'])}</div>"""
    return f"""<details class="entry{flagclass}{qual}" id="{pid}">
    <summary><span class="num"><b>{h(str(r["year"]))}</b><small>Paper {number}</small></span><span class="citation"><span class="copyTitle">{h(p['short'])}</span>{badge}
    <span class="ref">{citation}</span></span><span class="paperScore">{score}</span>
    <span class="arrow"><svg width="17" height="12" viewBox="0 0 17 12" aria-hidden="true"><path d="M2 2.5l6.5 6.4 6.5-6.4" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" fill="none"/></svg></span></summary>
    <div class="readingPanel">
    <p class="lead">{h(p['lead'])}</p>{flags}{evidence}
    <div class="bottom">{open_pdf}
    <a href="#{pid}">Link to paper {number}</a><a href="#portfolio">Back to overview</a></div></div></details>"""


def document(papers, reviewed, folder):
    need(isinstance(papers, dict) and papers, "Supply a nonempty portfolio keyed by paper ID.")
    entries = []
    totals = Counter()
    unscored = focus = 0
    for number, (pid, p) in enumerate(papers.items(), 1):
        need(re.fullmatch(r"P[0-9]+", pid) and pid == p["id"], "Use matching paper IDs such as P001.")
        status = counts(p)
        totals.update(status)
        unscored += not status
        focus += bool(p["flags"])
        entries.append(article(p, f"{number:02}", status, folder))

    def asset(name):
        return (ASSETS / name).read_text(encoding="utf-8")

    font = uri((ASSETS / "Newsreader-600.woff2").read_bytes(), "font/woff2")
    css = asset("dashboard.css").replace("NEWSREADER_URL", font)
    css += "\n/* " + asset("Newsreader-OFL.txt") + " */\n" + asset("journal.css")
    theme = asset("dashboard-theme.css").replace("filter:url(#dashboard-wordmark)", "background:#fff;padding:4px")
    sums = "".join(f'<span class="verdict {tone(key)}">{sign(key)}<b>{totals[key]}</b>'
                   f'<span class="meaning">{title}</span></span>' for key, title in LABELS.items())
    ribbon = "".join(f'<i class="{tone(key)}"></i>' for key in LABELS for _ in range(totals[key]))

    def quantity(n, singular):
        return f"{n} {singular}" + ("" if n == 1 else "s")

    count = (f'{quantity(len(papers), "publication")} · {quantity(len(papers)-unscored, "paper")} assessed'
             f' · {quantity(totals.total(), "central claim")}')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'">
<title>Research portfolio · Does It Hold Up?</title><style>{css}</style><style media="screen">{theme}</style></head>
<body class="folioView"><main id="portfolio"><header>{brand()}<span class="byline">Private publication review</span>
<div class="actions"><label class="fontChoice">Font
        <select id="journalFont">
        <option value="sans">Segoe UI</option><option value="mixed">Mixed</option>
        <option value="serif">Cambria</option><option value="original">Original</option>
        </select></label><button class="action" id="theme">Dark mode</button>
<button class="action" id="print">Print / PDF</button></div></header>
<section class="mast"><div><h1>Research portfolio</h1><p>{count}</p></div>
<div class="folio"><span class="stamp">Reviewed <time datetime="{reviewed.isoformat()}">{reviewed.strftime('%d %b %Y')}</time></span>
<span class="flagText">{FLAG}{quantity(focus, "paper")} with details worth clarifying</span></div></section>
<section aria-label="All published claims" class="run"><div class="ribbon" aria-hidden="true">{ribbon}</div>
<div class="counts">{sums}</div></section>
<div class="notes"><p>Blue marks findings that hold within stated limits. Orange marks a detail worth clarifying. A flag alone does not lower the score.</p>
<details class="scope method"><summary>How to read the scores</summary>
<p>This private review compares claims with the published evidence. Reproduction and new robustness tests remain open.
Missing files alone carry no penalty. Read the authors’ limitations and proposals for future research alongside each finding.</p>
<p>A green check means supported as written. A half-filled blue check means the evidence supports a narrower claim.
A maroon cross marks the number of unsupported claims. Grey marks open questions or unscored publications.</p>
<p>Orange flags count papers separately. Differences between tables, figures and text may reflect how each analysis handled missing responses.
The overview always covers the full collection.</p></details></div>
<nav class="listTools" aria-label="Browse papers"><div class="order"><h2>Papers</h2><span id="found" aria-live="polite"></span></div>
<div class="tabs"><button data-group="all" aria-pressed="true">All publications</button><button data-group="figures">Worth clarifying ({focus})</button><button data-group="qualified">With qualifications</button><button data-group="unscored">Unscored ({unscored})</button></div>
<input class="find" type="search" placeholder="Search papers" aria-label="Search papers and evidence"><button class="action" id="expand">Expand all</button></nav>
<section class="list" aria-label="Publications in portfolio order"><div class="listhead"><span>Year</span><span>APA 7 reference</span><span>Claim support</span></div>
{''.join(entries)}
<div class="empty" hidden>No matching papers. <button class="reset action">Show all publications</button></div></section>
<p class="smallprint">Private working copy · Publication evidence only · Keep the folder together for PDF links.</p>
{footer("", "")}</main><script>{asset("journal.js")}</script></body></html>"""


def build(folder, reviewed):
    papers = read(regular_file(folder / "Internal" / "portfolio.json"))
    page = document(papers, reviewed, folder)
    with (folder / "journal.html").open("x", encoding="utf-8") as output:
        output.write(page)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Private folder containing Internal/portfolio.json")
    parser.add_argument("--date", type=date.fromisoformat, required=True, help="Review date (YYYY-MM-DD)")
    args = parser.parse_args()
    build(args.folder, args.date)
