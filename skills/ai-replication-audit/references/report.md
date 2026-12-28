# One paper, from plan to report

## Private plan

For a new audit, date the plan before inspecting rerun results or prior verdicts. When resuming, document what was already known and date the remaining plan. Keep the original and explain later amendments.

- Record paper ID, published version, corrections, package version, approved inputs and checksums where permitted. Distinguish permission to run locally, process with a hosted model, disclose aggregates and redistribute files.
- Assign each central claim an ID. Save its exact wording and location wherever repeated, including qualifications. Map it to the population, period, comparison, outcome, units, target quantity and supporting exhibit.
- For each claim specify the inputs to trace, tolerances, a meaningful comparison and which individual or combined alternatives to run, with a reason. For a negligible-effect claim record the independent benchmark sought, its suitability, and what to ask if it is missing. Distinguish prior design choices from retrospective scenarios.

## Occurrences and issues

Use the [maintenance guide](maintenance.md). Keep the full inventory and its counts in the private evidence record. Tell readers which analyses were checked, what remains uncertain and how those limits affect the main results. Omit counts of printed locations. Include the printed, original and maintained values and the reason for any difference. Keep both [initial reviews](reviewers.md) and any third review in the private record. Record the independent calculation, code or numbered reproduction check, reviewer roles, credit, author response, disagreement, resolution and date. For every issue answer **What should the reader believe now?** and **What should a person reusing this result change?** Retain copies of superseded judgments.

## Local report

In one sentence, identify what the successful analysis started from and what was outside that run. For example, “The supplied analysis file reproduced the table, but access limits prevented rebuilding it from the original survey.” If there was no successful run, say where the attempt stopped. Keep inventories and hashes behind the report.

Lead with what held up, what changed for the reader and what remains unknown. Give the citation, audit date, protocol version, audit type, access limits and review roles. Show all three judgments with links to their evidence. Where relevant, pair a limitation with the authors’ proposed follow-up and cite its location. Distinguish those proposals from the reviewer’s suggested checks.

Repeat this table for each claim. Include its wording and source location above it. Use one row per required check when several apply.

| Check | Evidence to record | Judgment and reason | Completed / required |
|---|---|---|---|
| Reproducibility | Exhibit, published and observed values, uncertainty, sample size, tolerance and first attempt | | |
| Robustness | Baseline, alternative, rationale, estimates and intervals in the same units | | |
| Rigor | What the analysis measures, what the interval permits and whether the wording follows | | |

For each affected choice compare the original and corrected estimates with and without the alternative. Identify what the change isolates and keep invalid versions out of the robustness score. If no interaction is plausible, save that reason. Keep a private reference from each row to its inputs, command, environment, seed if relevant, log and output. Preserve failures, repair diffs and reruns separately.

Give each consequential finding and dispute, plus at least one favorable result per paper, a fresh check. Name the target, route, result and consequence. If competing readings change the verdict, show the source sentence, both interpretations and what each would score. Explain which the evidence supports. If neither wins, keep the affected judgment open. Record the strongest reasonable defense, the smallest necessary edit, disagreements and resolution. Identify any independent reader and any AI review separately. A slight overstatement can retain **Pass**. Quote it, propose clearer wording and explain why the substantive conclusion survives.

For the evidence record, use `Pass`, `Qualified`, `Fail`, `Unassessed`, `Pending` or `Not applicable`. Apply the protocol's coverage rule first within each claim, then across claims per dimension. Preserve a confirmed failure or qualification alongside incomplete coverage. A pass requires every applicable check to pass. Explain every gap.

## From the report to the paper page

Keep points, assessed counts and bounds in the private report. Show readers the [three assessments](scoring.md#descriptive-assessments), one approved reason per check and the evidence. Retain earlier versions and explain changes.

For a solo paper, open with the main question and a short answer that makes sense to someone unfamiliar with the study. Identify the comparison, population and timing when they matter. Paraphrase each result neutrally. If a claim needs qualification, say exactly what is uncertain or unsupported and what the evidence still shows. Use numbers in the summary when they change the interpretation. For example, "The two groups differed by four points, but the interval allows either group to lead." Never ask the author to rewrite every claim.

Flag a correction beside the affected result even when the conclusion survives. Explain the correction once and link to it. Keep the original wording, locations, estimates, uncertainty and reasons for the three judgments available through the expanded result or linked report. Keep coauthored details in separate private reports.

## Follow-up record

For each remaining discrepancy record the claim ID, publication target, best supported reconstruction, unresolved difference, question, author reply or pending status, rerun and consequence for each R. For each completed paper link the [small package, test record and change log](package.md). If blocked, link the usable parts and specify the missing step. A paper-only review cannot promise a tested analysis.

**Private reuse alert.** Flag a secondary error when it could change a reasonable use of a result. State which use, the printed and corrected facts and what to change. Keep the alert in the detailed report at any grade. Never count it as another scored claim, infer actual reliance or generate a journal request from the alert. Keep the private record outside the candidate archive.

## Author review and release

The author has the final say on which findings and corrections appear. Say so in each reader report. Keep the original assessment and all responses in the private record. Omit both the finding and the correction from every reader copy when the author declines either. Keep the same main claims and private scores. Withhold a public assessment if its explanation is private. If the author chooses to share, use the [sharing checklist](sharing.md). A private report is useful on its own.

Show the author the report, omissions and proposed disclosures together. Record individual sign-off, date and version. Preserve a dated correction history and require fresh review after substantive changes.

After sign-off, build a separate static HTML report from explicitly cleared fields alone. Keep the same judgments. Escape text, link evidence sections and point data requests to the authorized custodian. Inspect the rendered page, source, metadata and links for identities, private paths, restricted details and indirect disclosures. Test offline. Keep the export local. Never publish, send or contact editors from this workflow.
