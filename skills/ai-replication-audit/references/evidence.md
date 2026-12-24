# Checking the record

For the assistant. Do the file work for the author. These routines are local. They neither execute the paper’s code nor determine its scores.

## Keep three small records

1. A dated map of distinct main claims and all their occurrences. Assign an ID for each exact location and quantity. Log the article version, appendix, electronic supplements, prior corrections, page, table, panel, column, model, term and units where applicable. Track the pages and exhibits searched and any omissions. Read visual encodings and statements without numbers. For preregistered studies, link the dated plan and amendments to the relevant claims. Record the planned test, what was reported and what a rerun changes or why it was infeasible. Freeze the map before inspecting outputs.
2. Results from the original and maintained runs, matched by ID. Verify all join keys are unique at the required granularity. Never match by a convenient numerical value. Retain unrounded values, code, environment, input hashes, command and provenance in the private evidence. Run the second check from an independent calculation, without consulting the comparison results. Reconcile that check against the first, including exact prose implications, contrasts, uncertainty, counts and definitions. Mark differences explicitly.
3. An append-only issue record linked to the IDs. One cause can affect many occurrences. Keep numbers in the correction note and the machine-readable record synchronized by generating both from the current outputs. Verify all quoted text and labels on the rendered page. Keep separate records for simulation variation, open questions, alternative analyses, and actual corrections. Revisit previous entries when outputs change.

## What to keep with the records

Use the existing records to save the following details. Keep private steps behind the one-sentence starting point in the report.

- **Plan.** List the inputs and transformations feeding each main claim. Record the rationale for each combination of choices. For a claim of negligible change, record the source and units of the proposed benchmark and whether it was set independently of this result. Include a direct contrast and its uncertainty when the paper compares groups.
- **Results.** When a correction and another analytical decision may interact, line up four estimates in the same units. Show the original and corrected results with the decision held fixed, then show both under the alternative. Give sample sizes, intervals, assumptions and any omitted cells. Compare changes directly before claiming a difference between changes.
- **Review.** Identify the consequential findings, disputes and a favorable example, what the fresh review did and how it affected the verdict. Keep the words, both plausible readings and the reason for resolving or leaving a disagreement open. Record the affected use for every private alert.
- **Handoff.** Record each paper’s package path, access route, command, test status and next step. Preserve the original and correction history. A saved-output check can verify arithmetic without rebuilding the empirical result.

## Match at the right precision

Retain printed strings including trailing zeros, the minus sign and units. Normalize consistently before comparing. Format full-precision results to the printed precision using the appropriate rounding rule. If an archival log has fewer digits, compare only at the coarser precision and label that agreement limited. Respect inequality signs, percentages, significance keys and hedges. Test differences before rounding the component estimates. Preserve the original displays separately. Compare labels and plotted values to numerical output and verify the figure visually.

For random procedures, test whether different seeds actually affect the relevant result. Try the recorded seed, software and random generator when possible. For unseeded results, rerun enough draws to estimate the planned range and report the number of runs, variability and criterion. Judging a printed value compatible with variation is different from exact reproduction. Inspect shared errors even on an exact match. Classify a change to an estimand or a preferred new method as a separate analysis.

## Check every occurrence

Before looking at results run `python -B scripts/check_record.py freeze plan.json`. Preserve that digest with the dated plan. Put the digest in `plan_sha256` in the returns. A change requires a dated amendment and a fresh digest. This checks consistency. The original timestamp and authorship require the saved records.

For ordinary numerical entries put one quantity per ID, including SEs and sample sizes, and supply `numeric` with the exact units suffix and rounding convention (`half_even` or `half_up`). Use a plain decimal with its printed trailing zeros, plus that suffix. Record transformations to published units before comparison. In each returned check supply `raw` with finite decimal strings in those units for `original`, `maintained` and `independent`. The tool rounds to the printed place and requires all three matches for `agrees`. A missing run stays unavailable. Use an explained disposition for a discrepancy. For inequality signs, stochastic targets, figures read to pixel precision and verbal findings use the reviewed text fields and document the independent test and tolerance separately.

Use `python -B scripts/check_record.py compare plan.json checks.json new-folder` on one paper. The assistant creates both files. See the [fictional plan](../assets/example_plan.json) and [fictional checks](../assets/example_checks.json). Read the resulting private HTML and JSON together. A returned status of 1 with a record means open checks require follow-up. On any input error, inspect the diagnostic. Use a fresh destination each time.

The comparison writes `record.json`, `index.html` and a private `errata.json`. Each verified correction has one issue ID with all affected occurrences, the printed and maintained results, supporting evidence and the consequences for interpretation and reuse. Open checks stay separate. Include a verified title, DOI, source version and date in the plan when available, using `title`, `doi`, `version` and `date`. The generation date records when the file was made. It does not establish when a finding was confirmed. Keep each dated revision. When reopening a correction, preserve the prior entry and its ID in the issue history. In the new checks, mark the affected occurrence `open`, explain the outstanding question and remove the stale correction fields. Recheck its wording in the report, reasons and title. An open location changes coverage. Leave a score open if the unresolved evidence could change the judgment. Reconcile secondary issues in the [report](report.md) without adding them to the main claim denominator.

- The plan contains `paper`, `scope` (always `main`), `main_claims` and `occurrences`. Each occurrence has a stable `id`, a list of distinct main claim IDs in `claims`, `location` and `printed` as text. Put incidental secondary findings in the separate issue record. Never attach them to unrelated main claims. Every main claim must have a location.
- The run contains the same `paper` and a list of `checks`. Each includes `id`, `status`, `original`, `maintained`, `why` and a private `evidence` pointer. Supply the computed display strings from the analysis, preserving unrounded source output separately. For unavailable runs supply null and explain why. Missing IDs remain open. Duplicate and unexpected IDs stop the join.
- Use `agrees` for matching normalized displays, `compatible` for justified approximate or stochastic agreement, `choice` for a defensible alternative, `open` for unresolved evidence and `correction` for a confirmed defect. For nonnumeric conclusions use the statement as printed and the reviewed result as supported. A numerical fix needs a visible change at displayed precision. A label correction should compare the labels. For each correction supply a stable `issue`, `page_checked` set to true only after inspecting the page, `belief` and `reuse`. Keep a dated history of review, disagreements, credit and version changes beside these records. Scoring stays separate.
- The helper checks the structure and display agreement. It cannot detect an omitted passage, determine materiality, verify computation or authorize release. Inspect missing and conflicting evidence before scoring. Compare planned vs emitted IDs and counts. Disclose limitations on coverage.

## Existing maintained packages

When supplied and authorized, reuse Coppock-style [ground truth](https://active-maintenance-aec.github.io/guide/schemas/ground_truth.html) and [errata](https://active-maintenance-aec.github.io/guide/schemas/errata_entries.html) CSVs. Run `python -B scripts/check_record.py import ground_truth.csv new-folder --errata errata_entries.csv` to preserve source rows as text in private JSON. Omit the final option if no errata file exists. This is an import for review. Map source IDs and locations to the independently prepared plan, check every linkage and version, and record unmatched items. Rerun where authorized. A prior verdict cannot by itself supply evidence of a new rerun or a score.

## Maintaining the record

Maintain a script for each covered exhibit, a CSV beside each plot, a manifest with checksums and one entry point. Keep dated releases and original sources separate. Authors may later choose a persistent archive, linked repository or periodic checks. Never set up hosting, public deposits, remote execution, recurring tasks or external notifications automatically. Private inputs stay in authorized environments.

Adapted from Coppock’s [archive checks](https://active-maintenance-aec.github.io/guide/stages/01_archive_check.html), [comparison rules](https://active-maintenance-aec.github.io/guide/stages/02_ground_truth.html), [claims](https://active-maintenance-aec.github.io/guide/stages/04_claims.html), [rounding](https://active-maintenance-aec.github.io/guide/rules/rounding.html), [simulation guidance](https://active-maintenance-aec.github.io/guide/rules/stochastic.html) and [errata](https://active-maintenance-aec.github.io/guide/stages/05_errata.html).

## Input checks

Use the [design requirements](designs.md) and the [stopping rule](maintenance.md#when-to-stop) before fitting. The assistant prepares the trace plan and return. Use the same paper and claim IDs throughout. Reconcile every later run with the previous record and preserve its findings and logs. Verify the evidence behind completed checks. No coverage check can establish that an unlisted branch was tested.

Run the bundled regression tests after any change. In particular, scripts/trace_demo.py shows how four erroneous rules can reproduce stored answers, while a correct comparison remains clean. These examples check the software and cannot estimate a real-world detection rate.
