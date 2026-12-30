# From a private audit to a public record

The author has the final say on which findings and corrections appear. Declining either one keeps both private. The full set of main claims still determines the grades. Keep everything local until each paper, the scope and each disclosure have been reviewed. This skill never publishes, creates accounts, sends files or contacts anyone.

## Make the evidence easy to check

1. Prepare a separate export from allowed fields. State the selection rule, included papers, omitted or restricted items, date, version and what work was done by AI, the author and independent reviewers. Use the reconciled descriptions. Keep the provisional numbers private. If some papers cannot be shown, identify the public subset without disclosing protected details. Do not imply a full collection.
2. For each consequential issue, provide a stable location, printed result, corrected or reconstructed result, uncertainty, reasoning, the consequence for belief and reuse, a dated history, and one numbered check or command. Say when only an authorized analyst can repeat it. Include a route to raise a specific concern. Acknowledge contributors with consent and correct the audit when warranted.
3. Verify the actual export, HTML source, metadata, image, alt text and extracted package. Inspect for participant identifiers, including persistent pseudonyms, free text, credentials, hidden files, paths, sensitive logs, private correspondence and disallowed inputs. A previously public file still needs inspection. Retain private logs locally.
4. For a reusable public toolkit, separate generic code and fictional examples from all personal audit records. Verify attribution, redistribution permissions, setup, a clean demonstration and public links before recommending anyone copy it. Keep each author’s reports, errata and replication packages in their own workspace. No hosting decision is required. If the author later requests a public record, prepare a separately reviewed human-readable note and matching structured entries keyed by paper identifier, version, date and issue ID. Link from the paper’s page only after approval. Never export the private comparison files directly or promise that a search engine will find them.

## Reuse

Ask which original work the author wants others to reuse. One option is MIT for scripts the author controls and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for the author’s original commentary. Apply that choice only with approval. Identify exceptions, including quotations, datasets, third-party code and artwork. Preserve prior licenses and credits.

You may reproduce the Does It Hold Up? Venn diagram and Popular by Design logo in copies of the template and in the scorecards and dashboards it generates. The logos imply no endorsement. All other uses are reserved.

## Sharing without GitHub

You can keep the audit private. If you want to share it, a page on your own website gives readers one address to bookmark, even if the files move later.

- **Website.** If the site serves HTML and JavaScript, place the reviewed folder on it and link to `index.html`. Keep the folder structure intact. Open the page as a visitor and test the results, errata and downloads.
- **ZIP.** If the site only accepts attachments, put the scorecard image and a link to the ZIP on a page. Readers can extract the ZIP and open `index.html` offline. Test the extracted copy in a new folder.

For either option, start with an empty folder. Copy the approved `index.html`, `scorecard.png`, reports, permitted paper materials and any other linked files. Check every link, including those in reports and Markdown. Exclude `Internal/`, version history, private answers and restricted data. A single HTML file can display the scorecard and claims, but it does not contain the linked files.

## Private Journal

Use Journal for a private review of what published papers support. Reproduction and new robustness tests stay open. Missing data or supplements carry no penalty. Never infer intent or give the researcher an overall grade.

### Review rules

1. **Define the collection.** Verify authorship, versions and corrections. Record the source, date, selection rule and gaps. For a first-author and most-cited collection, retain both labels on a shared paper and give it one ID. Check for repeated samples. A citation count says how a paper entered the list. It carries no weight in the judgment.
2. **Identify the conclusion.** Record each distinct central claim once. Read the abstract, results, tables, figures, discussion and limitations together. Cite the result and the strongest relevant qualification. Give credit for limits the authors already state. Keep their future research proposals separate from their conclusions and from checks you suggest.
3. **Check the numbers in context.** Match the outcome, estimate, interval, model and denominator. Check exclusions, skipped questions, attrition, imputation and other missing-data methods before interpreting a discrepancy. [Recalculate selected statistics](statistics.md) and record remaining questions in the private Journal. Explain what the difference could change. A flag alone never lowers support.
4. **Judge the claim the authors made.** An unconfirmed hypothesis can be reported accurately. A failure to detect a difference cannot by itself establish equivalence. Check the interval and any justified margin. Describe the smallest defensible change to an overstatement.
5. **Compare relevant syntheses when available.** Match the population, outcome, design, timing and effect measure. Compare magnitude and uncertainty, note overlapping studies and distinguish later evidence from what was known at publication. Cite the source and explain any mismatch. A different pooled result alone does not overturn the paper.
6. **Reconcile and verify.** Give [independent reviewers](reviewers.md) the same claims and evidence. Refer disagreements for a third reading. Record who reviewed what, including any missing checks and whether authors responded. Leave unresolved judgments open. Check the final counts, citations and source links against the papers.

| Journal label | When to use it | Third assessment |
|---|---|---|
| Supported as written | The evidence supports the conclusion with the limits the authors give. | `Supported` |
| Supported with qualifications | A narrower conclusion holds. State the limit that changes the reader’s takeaway. | `Qualified` |
| Unsupported | The evidence is sufficient to judge, but the central conclusion does not hold even with a defensible qualification. | `Unsupported` |
| Open | Decisive evidence or agreement is missing. Say what would settle the question. | `Undetermined` |

**Worth clarifying** counts papers with one or more reporting questions. **Unscored** covers full texts summarised without claim judgments. **Awaiting full text** covers verified citations only. Neither group adds claims to the overview.

### Build and check the offline page

Use a fresh private folder outside the checkout. To try the fictional example, create an `Internal` subfolder. Copy [example_portfolio.json](../assets/example_portfolio.json) to `Internal/portfolio.json` and [example_journal.json](../assets/example_journal.json) to `Internal/journal.json`. Run the following commands from the skill folder, replacing `My Audit` with the path to your private folder.

To include the [five fictional statistical checks](../assets/example_statistics.psv), run this optional step first. It requires base R 4.1 or newer with a UTF-8 locale. For your own review, follow the [input and interpretation rules](statistics.md) and substitute your own file.

```sh
Rscript --vanilla scripts/stat_checks.R assets/example_statistics.psv "My Audit/Internal/statistics.tsv"
```

Check the output before building the page. Use the date of your review.

```sh
python -B scripts/journal.py "My Audit" --date 2026-01-15
```

Open `journal.html`. The example has three full texts, two assessed papers, three claims, one flagged paper and one pending reference. Each selection filter shows two papers. The overview stays fixed. Check the pending reference against `DOIs-to-find.txt`. The renderer preserves existing outputs and displays prepared judgments. It does not read or analyse PDFs.

With the optional step, three checks are **Verified**, one is **Worth clarifying** and one is **Uncheckable**. The table and figure question concerns the paper already flagged. The paper counts once. Both builds show two claims supported as written and one with qualifications.

- **Portfolio.** Use one ID per full text and an APA 7 reference split around the italicised journal and volume. Supply an HTTPS DOI link if available. Keep the first two `assessments` entries `Undetermined`. Use the table above for the third. Record reporting questions in `flags`. For an unscored summary, give its `kind` and an empty `claims` list.
- **Sources.** Optional PDFs go at `Internal/<ID>/article.pdf`. Count pages from the first PDF page. Use a section name when review copies have different pagination. For an online copy, set `full_text_url` on the paper. For a meta-analysis, add a `comparison` object with `summary`, `label` and `url`. Use HTTPS links and plain text.
- **Optional settings.** Omit `Internal/journal.json` for a simple portfolio. Otherwise use `title`, `scope` and `method` for the heading, selection and review notes. List IDs in `first_author` and in citation order in `most_cited`. Include pending IDs in the original rankings. In `awaiting`, map each missing ID directly to its reference fields. When a full text arrives, move it to the portfolio under the same ID and rebuild in a fresh folder.

The page contains all review text, including coauthored work and the pending list. Keep it private. For a full audit or a reader export, follow the local scorecard procedure below.

## Local scorecard

From the skill folder run `python -B scripts/dashboard.py card.json links.json folder`. For author-reviewed papers, prepare empty report directories in the output folder. For papers without questionnaire decisions, provide the separately checked HTML reports. The builder writes a new `index.html` and `scorecard.png` with an embedded image description. It checks the stable paper IDs, frozen plans, returned evidence and exact main result points against [claims.json](scoring.md#worked-example) beside `links.json`. Earlier records stay in place. Choose a fresh destination when updating a dashboard.

For the full questionnaire path see the [saved review example](../scripts/review_demo.py). The [simple example](../scripts/demo.py) illustrates the layout using fictional grades. For a new audit follow the reviewed example above. For a layout preview of an already checked extract, run `python -B scripts/render_card.py card.json preview.png`. This command reads no report or ledger. It accepts `--recent`, `--solo` and `--roomy`. Keep every eligible paper in the input, even when the author wants a shorter image.

### Apply the saved review

For each paper with a questionnaire, put its exact title, DOI and the following `review` object in its private `links.json` entry. Use a new report path such as `Audit/P001/index.html`. Use `Internal/ledger/author/index.html` for new reviews. When saved answers exist there, the builder stops if a reviewed paper lacks its map. The script reads older review paths relative to the ledger directory. Keep its `responses.json` beside the questionnaire. Never put either in the reader export.

```json
{
  "review": {
    "path": "author/index.html",
    "revision": 3,
    "items": {
      "q1": [
        "abstract.1",
        "table1.a"
      ],
      "q2": [
        "appendix.A"
      ]
    }
  }
}
```

Use the same `items` map that you supplied to `bind_review.py` before the author saw the questions. Use the decision revision from `read_review.py`. Map every review item to its occurrence IDs and cover every occurrence. Link each optional note to a question with `"item": "q1"`. An empty list is for a note with no corresponding occurrence. The builder checks the saved revision and the paper identity, then filters a copy of the evidence after scoring. If a finding or its edit is declined, every occurrence of that correction stays private. Unfinished proposals, qualifications and flagged automatic entries await resolution. The builder writes a separate evidence page and includes only the retained notes and corrections in the dashboard. Keep the full ledger and original answers unchanged.

For each claim in a bound review, add `reason_items` beside `reasons`. List the source question IDs for each of the three explanations in order. For example, `"reason_items": [["q3"], ["q4"], ["q2"]]` links each reason to one question. Use an empty inner list only for an independent explanation that draws on no review item. If a source becomes private, the output shows Withheld in place of that judgment and omits its explanation. Map separate concerns without a printed location to a note so they do not hide unrelated findings.

Read the claim summaries, explanations, image descriptions and attachments against the same decisions. The builder checks for copied passages and distinctive sentences, including common punctuation variants, across papers in the same questionnaire. It checks shared dashboard fields and text in errata and replication packages. Inspect paraphrases, short fragments, figures, binary attachments and linked files yourself. Remove indirect references to withheld issues. Retain the main claims, approved assessments and limits on what was checked. Never imply the author approved an external pilot. Keep both the Does It Hold Up? and Popular by Design logos on every scorecard.

### Start with an ORCID

Run `python -B scripts/orcid_works.py ORCID works.json` with the public identifier. Match the person to an independent source and check the author list and paper version before looking for replication archives. A public work list may omit papers, include multiple versions or omit their data links. Trace repositories from the article, journal and author pages. Record the data DOI or repository revision, license and checksums. Keep inaccessible materials open. Never run downloaded code during discovery. Supply the verified identifier or its full https://orcid.org/ URL with the author name to link the header. Leaving the identifier out leaves a plain name.

For an expressly requested private external test of selected results, set `review` to `external-pilot` and start `scope` with “External”. Document the selection and all omissions. This exception shows each selected paper with its real authorship and requires full report links even for joint studies. The selected results alone determine the displayed counts. Never present them as a grade for a whole paper or researcher. Keep simulated clicks out of author records and scores. Never turn on this exception for an ordinary self-audit.

### Prepare the reviewed extract

Build [card.json](../assets/example_card.json) from allowed fields only. The root contains a brief `scope`, ISO `date`, protocol `version` and `papers`. Optional fields are `author`, `orcid`, `materials_url` and `materials_name`. See the [optional materials link](#optional-materials-link). Begin the scope with "Fictional" or "External" for those exercises. The author line otherwise describes a good-faith AI self-audit. Document eligibility and limitations in the scope.

Each paper needs its short `name`, `year` (four digits with an optional lowercase suffix), verified `authorship` of `solo` or `coauthored`, optional journal `abbrev`, and `claims`. Supply the same authorship in new ledgers. Confirm it separately before reusing an older one. A neutral ID can replace the name of an aggregate-only paper in the private extract. For each distinct main result give `code`, `main` set to true, and `points` in reproducibility, robustness and rigor order. Include the same `assessments` array as in the private ledger. Preserve unresolved judgments as null with Undetermined in the matching position. See [the scoring rules](scoring.md) for legacy marks. Old `flag` and `finding` fields remain readable. Never paste a full private ledger into a card.

For `links.json`, key each entry by the exact year, one space and short name. For coauthored work give just its stable `id`. Keep the coauthor evidence private. For solo work provide the ID, a relative HTML `report` inside the output folder, review `roles` and `claims` indexed by code. Each result needs a neutral, specific `name` and exactly three short `reasons` in score order. State the comparison and its consequence so the reader can follow without opening the study.

```json
{
  "2024 Transit survey": {
    "id": "Fictional example · transit survey",
    "report": "evidence.html",
    "roles": "Fictional example with illustrative judgments.",
    "lead": "Which group was more likely to support transit?",
    "intro": "The two groups differed by eight percentage points.",
    "claims": {
      "C1": {
        "name": "The first group reported greater support for transit.",
        "description": "An appendix caption put the gap at seven points. The table and both runs gave eight.",
        "location": "Table 1 and the appendix caption",
        "reasons": [
          "The two sample shares differ by eight percentage points.",
          "The gap remains positive with equal weights for the two areas.",
          "This comparison describes the surveyed groups."
        ]
      }
    }
  }
}
```

### Optional materials link

If the author supplies a stable HTTPS address, set `materials_url` in `card.json` to their website, archive page or downloadable ZIP. Use the approved `author` name or set `materials_name` to their preferred short form. Preserve compound surnames and name order. Never guess a name from a URL. For example, a card with `"author": "María de la Cruz"` can use `"materials_name": "M. de la Cruz"` and `"materials_url": "https://example.edu/audit/"`.

The dashboard and PNG show the same address. Only the name is bold. Without an author-supplied URL, omit the whole materials line in both. The builder checks the original address offline. Use a public domain name and no credentials, tokens, query or fragment. Never strip a query or fragment to make a link pass. Ask for a stable alternative or omit the line. Before sharing, open the link as a visitor and verify the destination and scope.

### Scorecard content

The dashboard opens with counts by colour for each check. Each claim contributes three checks. Grey includes Undetermined, Not classified and Withheld. Choose **View scorecard** for the separate assessments, then **Audit overview** to return.

Use only approved details. Count each main claim once per check. Show the number of claims and papers in scope, the three judgments separately and the evidence behind each. Mixed collections show All papers and Solo-authored, with joint work represented only in pooled counts. In a collection, each claim number under a visible title opens that result. A single solo claim shows its question, finding and approved explanations immediately. Use **Open claim and evidence** to inspect corrections and sources. Limiting the titles leaves the counts unchanged.

- **Reproducibility** Can the original estimates be recovered?
- **Robustness** Is the result stable across analyses?
- **Rigor** Do the conclusions follow?

Use the [descriptive assessments](scoring.md#descriptive-assessments) in both formats. The private numerical cutoff has no role in the public summary. An earlier record without a description shows Not classified. If a linked explanation is withheld, display Withheld in its place without removing the claim from the denominator. For a saved author review, share only files generated by `dashboard.py` after filtering, never an image rendered from the private extract.

### Paper pages

- Start with the big picture. Use `lead` for the paper question, `intro` for a short answer and `setting` for essential context. Add `title`, `journal`, bare `doi` and paper-specific `scope` when verified. In the paper’s `links.json` entry, put `"handoff": "Papers/P001"` and `"package_kind": "original"` for a first release or `"package_kind": "updated"` for a revision beside `"report": "Audit/P001/index.html"` to link the [finished paper](package.md). Check the Markdown, PDF and replication README together. Only older records without a questionnaire may link an earlier ZIP. Reviewed packages require a verified export receipt. A short title opens this page. A separate publication link opens the DOI. Omit unverified links.
- Write a neutral paraphrase first. Use the result's `description` to say exactly what is uncertain or wrong and how much it matters. Include a number in the main explanation when it changes the interpretation. Never require the author to rewrite every result. Use `location` for a page or exhibit, `quote` for a checked original passage and `estimates` for a table with `caption`, `columns`, `rows` and an optional `note` on units or uncertainty. The reader can download the displayed estimates as CSV. Do not include individual observations.
- The builder groups confirmed corrections by issue from the checked record, flags the affected results and shows what changed below. Review these against the report and private errata. Add material questions or clarifications separately in an optional paper-level `notes` list. Each entry needs `title`, `location`, `body` and `codes` listing the affected main results. Use an empty list for a paper-wide note. Optional `more` expands on the evidence. Avoid duplicating automatic corrections. Keep incidental checks, coverage and authorized technical detail in the report.
- Use the same three checks on the scorecard, paper and claim pages. Each claim must link to its evidence. Show assessment counts separately for each check. Keep raw scores, letters and combined replication labels private.

### Check the generated files

The compact default lists all solo papers in reverse year order. Use **Display and downloads** in the header to change settings and export. On narrow screens, use the sliders icon. Mixed collections show All papers and Solo-authored. Only solo papers have titles and details. Each paper has equal weight. The five most recent option affects the titles only. Use the separate display panel to choose scope and spacing, download HTML or PNG, or print the preview on one US Letter page. Check the preview if browser or printer overrides apply. When a single PNG would exceed 32,767 pixels in height, use the five-title export. The full list remains in the dashboard.

Under **Theme**, **Auto** follows your device. Choose **Light** or **Dark** to set the dashboard and its paper profiles separately. The HTML download opens in Auto. Printed scorecards and PNGs keep their white background.

If your website has its own theme switch, add the class `audit-dashboard` to the hosted page’s `body` and toggle `dark-mode-html` on `html` with the site theme. The dashboard will show **Site** in place of **Auto**. Keep the standalone HTML as the download so it works independently of your site.

Use ordinary local files, a separate report for each solo paper and a private folder without linked directories. Open every title, result, correction, report, package and published link. Verify the paper ID or title and version against the linked report and package. For reviewed papers the builder checks the current answers, questionnaire and every file in the linked folder against the private export receipt. It stops on missing or changed files. Review the wording and code yourself for paraphrases of withheld findings. Describe material verification limits under “What the audit covered” and in the report. Keep printed-location counts in the private ledger. The compact image summarizes result judgments only. Compare the three assessments, counts and image description with the evidence. Inspect the PNG and interactive version together. Include a package only if its contents and permissions have been reviewed. The toolkit link identifies the repository. Check its availability before sharing.

**To exclude coauthored research**, open Display and downloads, choose **Solo only** and save HTML or PNG. A saved solo HTML file omits the combined summary and mixed downloads. The original file retains them. For a solo-only folder, prepare a fresh directory with empty folders for newly generated reports and copies of any separately reviewed solo reports and run `python -B scripts/dashboard.py card.json links.json folder --solo`. This checks the complete ledger before building the subset.

Use scope text that remains accurate for either selection. Check shared wording and attachments separately. The five-title filter keeps the full list in saved HTML. Relative reports and packages still need their neighboring files. A small group can reveal a collaborator's result even when names are omitted. Review disclosure separately before sharing.
