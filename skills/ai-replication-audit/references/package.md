# Author follow-up and replication packages

## Before closing a discrepancy

1. Pin down the exact sentence, table cell or figure and the article version. Reconcile samples, variable labels, formulae, weights, units, rounding and uncertainty against one another. Check saved outputs and the closest authorized source files. Distinguish what the code did from what the prose says. Before calling a result a numerical miss, match each named estimate and its uncertainty to the original factor levels and the printed row and column order. Test whether one documented ordering explains the affected panels. Verify against the instrument or output, preserve both label sets and state what changes for readers. If wording varied by task, compare the consistently worded tasks with the full set and report the difference.
2. Write down the strongest plausible reading and the reason for each alternative before fitting it. Use the survey wording, notes, code, version history or an author explanation. Change one assumption at a time, then combine directly related fixes. Keep all attempts. Label an explanation inferred after seeing the answers. A close fit does not identify what the author ran. Never search until a preferred result appears.
3. **Ask about every remaining material gap before final adjudication.** Group related questions by claim. Give the printed and observed values, the best explanation tried, the one file or decision that could resolve the difference and the consequence for the finding. Check for the answer in authorized sources and earlier replies first. Continue independent work. Record the answer and actually retest. Do not repeat a question the author has answered. When a reply is pending, give a provisional range where needed and identify the decisive next check.
4. Give separate findings for computation, robustness and inference. Record an unexplained discrepancy as a miss on that specific check after a fair reconstruction and author follow-up. Apply the protocol's materiality rule to the claim. A count typo can coexist with a recovered result. An assertion contradicted by the same figure still needs a correction. Distinguish an informal qualitative assessment from a precise frequency. Automated searches cannot establish respondent intent. Missing permission or unavailable evidence is an access limitation.
5. Ask only for permission still needed. Explain a concrete data-use concern before processing. If allowed, provide a conventional offline script with fixed inputs, a single command, aggregate-only outputs and a local review step. If AI access is restricted, the authorized analyst runs it privately and decides which summaries they may share. Local execution alone does not grant permission.

## The default handoff after one paper

At the end of each empirical audit, prepare a small private working package for the main claims, even when a larger collection is still in progress. Keep it private. A public release requires a separate decision. Respect requests to stop at inventory or reporting. If the author pauses mid-audit, save completed checks and the exact next step.

The author has the final say on what to include and whether to share it. If the author declines the finding or the correction, leave both out of the errata, replication edits and README. Keep the original analysis files intact. Keep three things in the paper folder. Use `Errata.md`, the matching `Errata.pdf` and one replication folder with a short README and the approved study files. Keep evidence pages, scores, decisions, logs, manifests and independent checks in the separate audit workspace. Link the dashboard to the report and the finished materials. Omit citation guides unless requested.

### Choose the replication folder

Check the paper, repository record and author’s account for an earlier public replication package. A private analysis script can need edits even when the author has never released a package.

| Verified history | `replication.kind` | Folder | Opening of the README |
|---|---|---|---|
| First package prepared for the audit from author materials | `original` | `Replication/` | Say how the package was prepared and which results it covers. |
| An earlier public package for this paper, including one with restricted inputs | `updated` | `Updated replication/` | Link the prior release, identify its version and summarize the changes. |

For a first package, a suitable opening is “I prepared this replication package for the audit using my original analysis files.” Use the author’s voice only with their approval. Mention a journal requirement only when verified for that paper. For a partial package, name the study or exhibits it covers.

An available survey or a private script alone cannot establish that the paper had a public package. An access barrier alone cannot establish that it lacked one. If the history remains uncertain, ask the author before choosing a label. Continue independent checks in the meantime.

Tell readers which files to obtain, where the scripts expect them and what they can run without them. Link to the provider’s access instructions. For files the author can offer, “available upon request” and any access conditions suffice. A contact link or email address is optional. Keep repository maintenance instructions and private paths out of the README.

For each historical input, identify the release used and check what readers can download today. Match each verified archive filename to the name the script expects. A working link can lead to a different edition. Flag unverified versions. Before recommending a newer file as a replacement, compare the sample, variables, coding, weights and results where relevant. If the check is incomplete, explain which results remain uncertain.

### Prepare the files

**Errata.** Begin with the audit date, published title, author, journal and DOI. Under "What the evidence supports," state which main findings hold and any qualification that changes how readers should understand them. Use the paper's own subject and outcome. The summary should make sense without the audit. When nothing material changes, name the finding that survives. Give minor details and secondary comparisons in their own entries. Include a supporting issue in the summary only if a main result depends on it. A difference in significance alone need not alter a substantive conclusion.

If the provider requires an acknowledgment or disclaimer, confirm the exact wording with the author. Put it in the optional top-level `data_credit` field as one plain-text paragraph before freezing the handoff. Both documents end with **Data source** when this field is present.

Next give a short definition of each check. Use the full names in every entry. Reproducibility covers discrepancies between reported results or labels and the analysis. Robustness covers sensitivity to reasonable alternatives. Rigor of inference covers what the evidence can establish. Include every dimension affected by the specific issue. A check that confirmed the result without qualification needs no label on that issue. If a needed dimension is missing from the evidence record, verify it before export.

Use the final review decisions to include accepted corrections and verified automatic entries. Keep disputed or unresolved proposals in the private record. Use **Major issues**, **Minor issues** and **Labeling issues**, in that order. Skip empty sections. Group closely related entries within a section. Give the published claim, where it appears, the issue, the correction and its consequence. Identify reconstructions. Retain technical terms such as "standard error." Omit grades, reviewer names, voting history and logging status. Check the PDF against the Markdown. Keep each table with its explanation. A long table can continue on later pages with its column headings repeated. Only the scorecard has a one-page limit.

**Code.** Keep the original language and file format. If a study used R, supply an updated R script or R Markdown file. Retain the original byte for byte when safe and permitted. Mark each change where it occurs and preserve unaffected code. For a restricted or unsafe original, point to the source and provide the smallest safe replacement with its exact insertion point. Keep independent checks in the audit, even if they use a different language. Avoid extra runtimes, helper scripts, synthetic data and outputs unless needed or separately requested. Supply short access and run instructions, including limitations. Uploading code or asking a journal to publish a correction remains optional.

If inputs, software or permissions block a run, hand over the permitted code and a precise account of the starting point, missing input and next test. A script that runs on example data, or a check of saved estimates alone, cannot establish that a package rebuilds a result. Distinguish tested, partly tested and untested components.

## Build the finished paper

Prepare the contextual prose from the verified results. Never copy raw questionnaire notes, votes, a score or a private path into the prose. The assistant supplies these files. The author need only review findings that require judgment. Use the bundled exporter so that both documents have the same opening, sections, tables and typography.

From the skill folder, use local paths to the private inputs and a new destination under an existing `Papers/` folder. The PDF renderer uses ReportLab 4 or newer. It uses Georgia and Segoe UI when available and substitutes local fonts elsewhere. Check special characters and page breaks on the target system.

For a questionnaire linked to a scoring ledger, review the exact draft against the decisions, including the audit date, conclusions, table values, README and all proposed files. Freeze this checked handoff before exporting. The first command records private checksums beside the handoff. The second compares the draft and each permitted file to that record before creating the paper folder. If anything has changed, recheck the affected material before freezing a new version. Keep earlier records. Freezing records a consistency check and grants no permission to publish.

```sh
python -B scripts/export_paper.py --freeze "My Audit/Internal/P001-handoff.json"
python -B scripts/export_paper.py "My Audit/Internal/P001-handoff.json" "My Audit/Papers/P001"
```

Keep one private UTF-8 handoff per paper directly inside Internal. Use paths relative to that file. The replication source folder holds the README, scripts and any manually checked files. File names under that source are preserved inside the package. Use the single questionnaire in Internal/ledger/author for every reviewed paper. This example illustrates a single verified label correction in an R study.

```json
{
  "paper": "P001",
  "as_of": "2026-03-04",
  "title": "Transit survey",
  "author": "Fictional study team",
  "journal": "Fictional study",
  "doi": "",
  "review": "ledger/author/index.html",
  "revision": 3,
  "summary": {"ids": ["q1"], "text": "The main comparison holds. Support for transit was eight percentage points higher in group A."},
  "entries": [
    {
      "ids": ["q1"],
      "dimensions": ["R1"],
      "heading": "Difference in transit support",
      "location": "Appendix, Figure A1",
      "body": "The caption reports a seven-point gap. Support was 58% in group A and 50% in group B. The caption should report eight percentage points. The comparison in Table 1 is unchanged.",
      "tables": [[["Difference", "Printed", "Corrected"], ["A minus B", "7 points", "8 points"]]]
    }
  ],
  "replication": {
    "kind": "original",
    "source": "P001",
    "readme": "README.md",
    "scripts": [{"original": "figure.R", "updated": "figure-updated.R", "items": ["q1"], "marker": "# Correct the caption"}]
  }
}
```

- Use the actual audit date and verified bibliographic details. Supply a bare DOI, or an empty string if none. For a paper with only minor or labeling issues, use the object above. List the IDs of all included issues and supply a brief, checked account of the main finding. An empty list or legacy free text gives a generic statement limited to the listed issues. With no entries, use `"summary": []` for a neutral statement. If the author separately approves a specific summary of the evidence, record the exact text as `"summary": {"ids": [], "approved": true, "text": "Transit support was higher among respondents in group A."}`. Check that no withheld issue or proposed correction appears even indirectly. Never imply that a paper passed all checks because it has no public issues.
- For major corrections, supply a list of points. Each point groups related accepted IDs, names their main claims and the checks materially affected, and states the consequence in plain language. For example, use `"summary": [{"ids":["q3"],"claims":["C1"],"dimensions":["R3"],"text":"The two surveys covered different routes, so the increase in journeys remains uncertain."}]`. Use each major ID once. Keep IDs and check codes out of the prose. The exporter checks links and coverage. Verify the substance against the paper and original plan, including the actual outcome, reference group, and strength of the claim. Convert older free-text major summaries to linked points before exporting. Include the claim ID on each major check and the verified dimensions on every source check.
- Use the [saved questionnaire](author-review.md) with its adjacent `responses.json`. Use the paper key, matching title and DOI, and the current revision from `read_review.py`. Read the full evidence and wording. The exporter checks for two agreements or an unflagged automatic entry. It excludes pending, declined, flagged and unsupported proposals. Never transfer simulated answers into a real review.
- For a previously reconciled audit, replace `review` and `revision` with `"checks": "P001/final.json"`. Use the verified final decisions only. Keep the source record, date, evidence and any unresolved questions in the audit. Include `paper`, `doi`, `as_of` and a `checks` list. Older final records without `paper` must match a verified DOI. A check has an `id`, a `category` of `Labeling error`, `Minor issue` or `Major issue` and, for included corrections, an `erratum` with `status` of `automatic` or `agreed` and verified `text`. Only labeling errors qualify as automatic in this record. Leave `erratum` empty on all other checks. Never manufacture agreement or substitute the preliminary comparison log. The [fictional demo](../scripts/demo.py) creates this example under `Internal/P001/`.
- Use each eligible ID once. Group related issue IDs only within one section. For each entry, set `dimensions` to the affected checks, such as `["R1", "R3"]`. Only codes supported by the source checks are allowed. Cover each linked issue with at least one of its verified dimensions. The exporter can infer a single applicable dimension. When the source names several, select the ones relevant to the correction explicitly. The exporter orders sections by impact. Write each body in plain prose, beginning with the published claim and explaining the discrepancy before the correction. Use optional `tables` for rectangular arrays of display strings with a header row. Check the generated document against the evidence, including any qualifications and units.
- Set `replication.kind` on every new handoff and copy that value to `package_kind` beside `handoff` in the paper’s `links.json` entry. Earlier records that omit these fields keep their previous `Updated replication/` paths. Check the history before reissuing an older package. Use the same folder in the evidence report and any DOI index.

### Choose the files to include

Check redistribution rights for each script, dataset and attachment separately. A public download or a license for catalog metadata alone cannot settle file permissions. Record the source, version, permission and any conditions privately. Retain credits, applicable licenses and notices on the copies you supply. Identify your changes.

In `replication.scripts`, list each permitted original. Use `{"original":"model.R"}` for an unchanged file. Pair each revised file with its original and a new comment excerpt as shown above. Map each analytical edit to accepted correction IDs in `items` and inspect every changed line.

If an original is restricted, unsafe or lacks clear reuse rights, omit it and link to the source where possible. To supply a separately cleared addition, name the omitted file in `replaces` instead of `original`. The exporter never opens it. Keep uncleared code out of the addition. Specify the insertion point and access route in the README. If no code can be supplied, use `"scripts": []` and `blocked` with the README’s explanation.

If the only change is a path or software setup repair, verify that the same inputs yield the same results. Describe the fix in the revised script. After approval, replace `items` with `"technical": {"kind":"path","reason":"Read the same file from the project directory.","approved":true}`. Use `environment` for a software setup repair. Keep this record private. An edit to the data, method or result needs the ordinary correction review.

### Manually checked files

Keep notebooks and other unsupported formats in their original software. The exporter can include each checked file alongside the plain scripts. This also covers inputs the author has permission to distribute. Leave restricted files out and explain access in the README.

1. Inspect the exact candidate file, including stored output, embedded data, paths, credentials, comments and metadata. Check the author's decisions and permission to include this copy. Never mark a file approved solely because it runs. Keep an unedited original privately if the reader copy needs changes.
2. Use the [private package check](package-check.md) to obtain each file's SHA-256 digest. In `replication.manual` add one record per approved file. The following fictional example shows a notebook-only package. Replace the sample digest with the digest of the checked file.

```json
{
  "kind": "original",
  "source": "P001",
  "readme": "README.md",
  "scripts": [],
  "manual": [
    {
      "path": "analysis.ipynb",
      "role": "original",
      "sha256": "e198b126bae723a5434a915d80d2038d5ed3268f2b50448ded9dc281e6b30199",
      "reviewed_by": "Study author",
      "permitted": true,
      "approved": true
    }
  ]
}
```

3. Use paths relative to `source`. Use role `original` or `updated` for code, `input` for permitted data and `support` for other files. Identify who inspected each file in `reviewed_by`. Record permission to include the file in `permitted` and approval of that exact version in `approved`. A revised notebook also needs `items` or the approved technical repair described above. Keep the permitted original alongside it. If no code can be supplied, use `"scripts": []` and add `blocked` quoting the README's explanation.
4. Export into a new folder. The exporter copies only the README and the listed files. It checks file identity and preserves the original bytes. It cannot establish rights, verify conclusions, or recognize every paraphrase of a withheld item. Review the reader files, test the package and then add the [dashboard links](sharing.md).

The private export receipt records checksums of the exported files and links them to the saved questionnaire and decisions. If an approved file changes, repeat the affected checks and update its approval and digest. Rebuild affected outputs from the reviewed evidence and decisions. Keep prior receipts private and intact.

## A first release or a documented update

Use [the maintenance workflow](maintenance.md). Preserve the dated original, record the verified manifest and starting inputs, and compare it with the maintained version. Include one command to run the package and numbered evidence checks for consequential corrections. Save numerical values behind plots. Run the extracted package twice in fresh sessions. Compare stable numerical outputs and diagnose unexpected differences. For random results apply [the evidence rules](evidence.md). Report blocked steps and changes in access terms. A clean-run check must never discard a necessary input or mutate the archive.

Reuse verified analysis code. Keep private audit files separate. Follow the [Social Science Data Editors README guide](https://social-science-data-editors.github.io/template_README/) and applicable repository requirements. The abbreviated checklist below is a working minimum.

- Identify the paper, author, version, date and precise scope. For an update, identify the original deposit and version, preserve it unchanged, and give a dated change log with original and revised results, reasons and effect on interpretation. Include a correction route for the article if needed. A replacement package cannot by itself correct published text.
- List each input, citation, release, local filename, preparation step, access conditions and route for eligible researchers. Address code and data permissions separately. Never assume permission to redistribute. Identify the earliest reproducible step and any restricted or prepared input.
- Provide one relative-path entry point, software and package versions, seeds, resources, approximate runtime and a short mapping from outputs to exhibits. Comment coding choices that affect interpretation. Retain the original and alternative estimates side by side. Avoid installation, network requests, machine-specific paths and source edits.
- Build from an allowlist. Review contents for records, identifiers, local paths, credentials, hidden metadata and disclosure risks. Extract in a clean folder, run on authorized inputs under the protocol's safeguards, compare outputs with the audit, and record failures and checksums. State exactly what ran. A private test with author data cannot establish public availability.
- Show the author the candidate and scope, outstanding rights, suggested corrections and the test status. Add a release note for an intended release. Require separate approval before sharing, publication, submission or journal contact.

Follow [the package check procedure](package-check.md) for every paper. Record all design checks, the two clean runs and the comparison with the verified audit outputs. A script that repeats a saved error can pass an output comparison. Keep this readiness judgment separate from all three scores.
