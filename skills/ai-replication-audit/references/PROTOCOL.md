# Does It Hold Up? · Audit protocol

Use the [audit algorithm](../ALGORITHM.md) for decisions and grading. This guide explains how to carry out the checks.

This voluntary self-audit helps authors check quantitative social science with the original data. The grades describe evidence for particular results. They carry no judgment about the quality or importance of the paper as a whole. Explain mechanisms and consequences without attributing intent. Fraud detection is outside scope. Apply the [scoring guide](scoring.md) to three questions about each main claim.

| Check | Question | Evidence |
|---|---|---|
| Reproducibility | Can the original estimates be recovered? | Original data, code and outputs compared with the published results |
| Robustness | Is the result stable across analyses? | Defensible changes to the analysis of the same data |
| Rigor | Do the conclusions follow? | The authors' exact words compared with what the design and estimates establish |

A researcher can report a fragile estimate accurately. A stable estimate from a survey of intentions may tell us little about actual behavior. This self-audit uses the original materials. Independent replication with new observations falls outside its scope.

## 1. Define the collection before looking at the results

Define which papers qualify before seeing how any of them score. Specify the eligibility rule, date, exclusions and whether the collection covers all eligible publications or a selection. State whether it includes solo work, coauthored work or both. Confirm authorship for each paper and note any limits on reporting aggregates. Credit only the people who actually reviewed a report. Label assessments of someone else's research separately.

Ask for one folder per paper and a private destination for the results. The author can select several folders in one batch. Never infer that choosing a folder clears everything in it for reading, execution or sharing.

**Check access before inventory.** Confirm which agreement covers the proposed use and whether it requires written approval. Check permission separately for local execution, AI processing, publication of results and redistribution of each script and dataset. For an earlier analysis, verify which terms applied at the time. Keep permissions in the private record.

If AI access is restricted or unclear, keep those files out of the assistant’s workspace, including local indexing, previews and logs. Have an authorized researcher run the code separately and check which summaries may go to the assistant. Apply the provider’s disclosure rules before sharing, including limits on small cells, totals and values readers could infer by subtraction. Include any required acknowledgment and disclaimer in the reports.

Use a local file picker or helper to propose candidates from names and file types within the selected folders. Do not search the rest of the computer or follow links out of scope. Keep filenames, paths and the inventory local. Allow manual selection. Confirm which paper, appendices, instructions, code, archives and data may be used before opening their contents. Check permission before reading restricted files. Review archive members and dependencies locally and allow only the necessary inputs. Keep unrelated files outside the execution environment. If a local selection step is unavailable, ask the user to supply the cleared files directly.

Match papers to packages by identifier and version first. Confirm the matches before running any code. Treat similar titles and filenames as suggestions. Flag missing, duplicate and uncertain matches. Keep unmatched papers in the inventory. Record the published version, corrections, appendices, package source, access terms and file checksums. Preserve the original package unchanged. An author's private working files can explain a discrepancy but cannot silently replace the deposit a reader received.

If copying is prohibited, work in the authorized environment or record the access limit. Only permitted material may reach a local or hosted model. Check the whole payload, including excerpts, file metadata, tool output and errors. Public papers may identify their authors. The procedure offers no guarantee of anonymity. Keep restricted records and raw logs out of prompts. If permission is unclear, withhold the affected material and continue with authorized checks. Keep processing local when the author requires it. If a hosted model is the only option, skip that step. Never send audit records to a central registry or to I4R. Allow a paper-only review or a manually supplied, cleared summary. Run unfamiliar code in an isolated, disposable workspace with no credentials, unrelated files, shared drives or network access. Where isolation is unavailable, record the blocked run. Never install project dependencies into the host environment by default.

## 2. Identify the claims that carry the argument

Before executing code, read the title, abstract, introduction, results, discussion, limitations, recommendations for future research and conclusion. Record every distinct claim whose removal or reversal would change the main answer. Preserve the exact text and location of each version, including qualifications. Count repetitions once. Distinguish the authors' findings from cited results, speculation, and claims by journalists or other readers.

For each central claim, list the comparison, population, period, outcome, units, intended quantity and supporting exhibits. Check every occurrence in the article and all appendices, including repeated labels, caption text and notes. Identify the relevant estimates, uncertainty measures and sample sizes. Explain what change in sign, size, precision or interpretation would matter. For a claim of negligible effects, first look for an independent, outcome-specific benchmark in prior evidence, an earlier design document or an applicable policy threshold. Record the source, date, units, population, contrast, time horizon and direction before inspecting results. Distinguish an external argument for importance from an author’s predeclared test margin, a post hoc illustration or a minimum detectable effect. Check conversions between raw and standardized scales. A margin specified for one outcome need not apply to another. If the basis is missing, ask the author for a substantive rationale, label retrospective input and show the interval and sensitivity to plausible values. Leave practical equivalence open if it depends on a threshold the evidence cannot justify. Assess supported narrower claims separately.

Before inspecting rerun results, save the list of required outputs and checks for each claim, rounding tolerances, and what would qualify or overturn the finding. Date and explain any additions. Report secondary discrepancies separately so that a typo in an appendix cannot determine the verdict on a central claim.

### Coverage and maintenance

Apply the [maintenance workflow](maintenance.md) and [evidence checks](evidence.md). Map every occurrence of every main claim throughout the article and appendix, including displays and qualitative restatements. Keep location coverage, correction counts and the number of distinct scored main claims separate. Preserve failures, original results and maintained results. Test regeneration without supplied caches when feasible. Inspect agreement for shared mistakes and check prose independently.

## 3. Run the three checks

### Reproducibility

Start with the deposited instructions and original code. Documented configuration, such as setting a directory, counts as an original run. Record the command, environment, dependencies, seeds, logs and whether the analysis began with raw or processed data. Keep the first attempt, including any error. Apply necessary path or compatibility fixes to a copy, show the exact changes and rerun. Where a historical estimate differs, check whether software versions, defaults or a retired procedure explain the difference before calling it a calculation error. Report any consequence for the conclusion regardless of the cause. Label an independent reconstruction separately. Synthetic examples can test software but cannot verify published numbers.

Trace what feeds each main claim even when every number agrees. Identify the unit, legitimate repeats, join keys, plausible ranges, exclusions, missingness, treatment delivery, coding and denominators. Verify those steps against source information and recompute critical derived variables when permitted. Investigate anomalies in context. Expand to unrelated files only when a shared fault is plausible or a broader review was requested. Keep the release privacy check comprehensive regardless of analytic scope.

Match outputs by exhibit, panel, model, term and units. Compare estimates, standard errors or intervals, sample sizes and underlying figure values where available. Use the published rounding precision, with documented exceptions for simulations. Show matched, compared and planned counts by output type. Missing inputs and mismatched values have different meanings.

Before calling a difference an error, compare who contributed to each table, figure and model. Distinguish recruitment, eligibility, attrition and item nonresponse. Check how exclusions, missing-data methods, weights and standardisation affect the comparison. Record an explanation when the evidence accounts for the difference. Otherwise state what remains to be verified. A missing-data rule alone does not establish how many cases it affected.

### Robustness

Use the closest defensible alternatives that address the same question. Aim for two or three consequential choices per main result where the design permits. Explain each choice before running it. Examples include a plausible dependence structure for standard errors, an alternative functional form or a different treatment of missing values. Record failed checks as well as successful ones. A change of population, intervention or target quantity belongs in a separate extension.

Plan single changes first. Combine choices when a specific mechanism links them, such as weights defined on different sets of complete cases. Record the reason, affected contrasts and comparison plan before running each combination. Mark later additions exploratory. Keep every attempted result. Do not multiply a claim’s weight by the number of specifications.

After a verified implementation mistake, run the full planned set on the corrected analysis. Identify which alternatives could interact with the faulty step. Repeat those alternatives with the old code, holding the other inputs fixed where feasible, and compare the changes on both baselines. Explain omitted pairs and separate changes to the sample. The erroneous version diagnoses the error and never counts as a defensible specification. Preserve the original computational finding.

Compare estimates and intervals side by side in substantive units. A change in statistical significance alone cannot decide robustness. Stable but imprecise estimates can pass this check while failing to justify a claim of no effect. Label every version.

For each alternative state what happens to the direction, magnitude, precision and practical implications. Name the assumption that matters. Use the planned criterion for a consequential difference and explain its basis. If no defensible practical threshold exists, describe the estimates and intervals without inventing a cutoff. Avoid counting how many models cross a significance threshold.

Choose the [robustness description](scoring.md#descriptive-assessments) from the evidence. An eight-point and a two-point benefit have the same estimated direction. If practice would change at five points, explain the sensitivity of that decision and show both intervals. A conclusion confined to the observed direction may still be warranted. Assess the actual words separately under rigor.

### Rigor of inference

Grant the authors their stated assumptions for this check and identify what follows. Record any independently demonstrated design or coding defect separately. Ask three questions.

1. **Does the analysis answer the question being asked?** Check measurement, construct validity, the quantity estimated and the fit between the hypothesis and the actual comparison.
2. **Are the results sufficiently informative to support the claim?** Examine precision, effect size and the implications of the interval. Use a minimum detectable effect to describe sensitivity. Use intervals or a justified equivalence test to say which differences the evidence rules out.
3. **Do the authors' conclusions stay within the bounds of the evidence?** Check causal wording, population, time, generalizations, theoretical interpretation, policy implications and certainty. Ask whether the study distinguishes mechanisms only when the authors claim to have established one. Allow clearly labeled conjecture.

Where a study was preregistered, retrieve the dated plan and any amendments. Compare the planned outcomes, samples, comparisons and models with the paper, supplement and code. Look for omitted tests and check which analyses the paper calls confirmatory. Where feasible, run any consequential omitted or changed test as planned. Assess how the evidence affects the claim under the existing three checks. A missing plan or a departure alone carries no penalty.

For each concern, give the strongest defense of the original wording and the smallest revision the evidence requires. Separate an untested claim from one contradicted by evidence. If the data are unavailable, a judgment based on the published evidence alone must say so.

#### Review the actual comparison

Before author feedback, directly test every claimed difference or change between estimates, with the appropriate covariance. Show the smallest meaningful effect, interval and design sensitivity where relevant. Significant results in one group and insignificant results in another cannot establish a group difference. Address underpowered comparisons and null claims before attributing an absence of effects. Record any unavailable uncertainty or identification limit.

### Follow up on missing evidence

Use the [follow-up and package checklist](package.md). Distinguish a textual error from an analytical error. Test plausible readings, record inconsistencies, ask a targeted question and rerun before deciding. A failed check can coexist with a supported main conclusion. Lack of access alone cannot establish a miss.

## 4. Adjudicate and score

Each reviewer independently locates the most prominent wording, the result and the strongest relevant qualification in the full paper. Record the exact passages and pages. Report any missing section or unreadable passage, and amend the dated plan before relying on newly found evidence. Distinguish the authors’ own statements from third-party reporting. Credit a qualification where it limits the claim. Explain any remaining discrepancy at its actual location. A limitation acknowledged and respected in the conclusion does not warrant a second deduction for rigor.

Read proposals for future research alongside each relevant limitation, wherever they appear. Cite the passage and say which question the authors leave open. Credit any boundary they actually observe in their claims. A proposed study by itself neither establishes a finding nor warrants a deduction. Check whether the abstract or practical advice treats that open question as settled.

**Give the author the benefit of the doubt.** Read the central claim in context and state its strongest reasonable interpretation. Write the smallest edit that would make the statement accurate. Would the change alter what a reasonable reader concludes happened, to whom, by how much or with what certainty? A downgrade requires a concrete answer. Check the impression left by the abstract and conclusion even when the limitations section is careful.

Use the [same decision rules](../ALGORITHM.md#7-record-the-three-assessments) throughout. Keep the evidence for each judgment, including small clarifications that leave the underlying result intact.

Assess the cumulative effect of repeated small overstatements. Apply the same rule to favorable and unfavorable results, to the author's work and to others' work. Agree on the standard before seeing the collection's pass rates. The private report, dashboard and social image use the same decisions. There is no target pass rate. A change of judgment requires evidence and a dated explanation.

Apply the [independent review procedure](reviewers.md) before author feedback. Two reviewers separately assess every main claim and check. A third reviewer adjudicates disagreements only, including single reports of an error. Resolve by evidence and leave undecidable questions open. Record the finding, the strongest counterargument, a different calculation or source check, the outcome and any score effect. Verify a proposed repair as carefully as the criticism. Explain when no favorable example or independent route is available. Identify the roles of AI, the auditing author and any independent reader. Label any second AI assessment as such. Preserve objections, changes to proposed scores and the reasons for each change. If the author and the audit disagree about wording and the difference affects a verdict, show both defensible readings, the evidence for each and the resulting judgments. Give reasons for preferring one. If the text and evidence cannot decide, keep only the disputed dimension open and show the usual bounds. Never average the readings, silently select the more generous one or count the claim twice. A contradicted factual statement cannot be rescued by substituting a new claim.

**Before disclosure the author reviews each report.** A private audit may end without sign-off. Show the exact report, omissions and disclosure decisions together. Ask the author to confirm that the report covers the central claims, describes what was actually rerun, acknowledges known problems and distinguishes verified corrections from open questions. Record the reviewer, version and date. Any substantive change requires fresh review. Keep unsigned papers in the collection count. Never treat a batch approval as individual review. The public summary identifies this as a self-audit.

Document which tests ran, which inputs were missing and which tests did not apply. Explain any missing permission or unresolved dispute. If a decisive check remains unresolved, mark it Open and preserve any confirmed findings alongside it. A verified rerun can support a claim even if readers have to apply for data access.

### Private scores and reader assessments

Record a verified labeling error without deducting points when the calculation reproduces exactly and the interpretation stands. If another issue affects the same claim, explain its effect separately.

Use the [scoring guide](scoring.md). Score each distinct main result once per check. Give each main result equal weight within its paper and each paper equal weight in the group grades. Average unrounded scores before assigning letters. Show Open for an unresolved average and keep its possible range in the private ledger.

Use the three reconciled assessments separately for readers. Keep numerical diagnostics and legacy classifications private. A change in robustness alone provides no evidence of an error in calculation, poor reporting or intent.

## 5. Let readers follow an assessment back to the evidence

Keep one record per paper, claim and check. Generate every view from those records. The private record includes input versions, access permissions, source locations, expected and observed values, tolerances, alternatives, outputs, confidence, decisions, objections, reviewer, date and correction history. A release uses only fields explicitly approved for disclosure.

- **Paper report.** Lead with what holds up and what needs qualification. State the starting files and the earliest unchecked step in one sentence. Retain the file inventory in private. Deliver the [small tested package](package.md) as each audited paper is completed. Link each assessment to the wording, evidence, rerun status, alternative estimates and the reviewer's reasoning. Separate access limits from scientific findings. Include the paper, authorized package links, audit date and protocol revision.
- **Scorecard.** Show [claim counts for each check](sharing.md#scorecard-content) across the selected papers. A mixed collection shows All papers and Solo-authored. Include coauthored work only in the aggregate. Keep points, grade averages and counts of printed occurrences private.
- **Citations.** Use surname and publication year. Use existing bibliography suffixes when available. Otherwise assign a, b and so on in alphabetical title order to papers sharing the same label, before looking at the scores. Keep each suffix with its paper across changes in display order and corrections. Give a later addition the next available suffix. Show full titles and authors in the reports.
- **Order.** Show all solo titles newest first, including unfinished assessments. Keep year suffixes stable across revisions. Offer the five most recent solo titles as a shorter view. Calculate each summary over its entire group before limiting the titles. Never use grades to select papers.
- **Dashboard.** Link each solo title to its paper page. Link each claim number in a paper row to that result. Explain the finding in plain language and flag any correction there. Include the three reasons and a route to the evidence. Keep the scope, access limits, omissions and review roles in the paper record. Readers can open the reports without installing the skill.
- **Sharing.** Use the [disclosure checklist](sharing.md). Include the scope and date. Supply alt text with any shared image and a link to the complete approved record when available.
- **What to say.** Name the check and explain its consequence. If a problem turned up, describe what the author would correct, which conclusions change and what still holds. The most informative example may be an older study outside the image. Link to its report. Treat the decision to share as separate from the audit.

## 6. Keep reports and data separate

Keep reports local until the user reviews the exact export and explicitly authorizes publication. Build from approved fields into an empty folder. Check its files, HTML source, metadata, images and links for participant information, small cells, copyrighted text, credentials, paths and restricted outputs. Omit unapproved fields entirely. Hidden rows in an HTML page are still downloadable. Check that totals, filters and changes between releases cannot reveal suppressed results. If even a score cannot be disclosed, use Withheld in the public view without changing the private judgment. Suppress revealing totals and label any partial collection.

| Access situation | What a reader can do |
|---|---|
| Public package | Open the original versioned package. |
| Requests accepted | Apply through the authorized repository or custodian. The custodian decides. |
| Author accepts requests | “Available upon request” is sufficient. State any conditions. Omit personal contact details unless requested. |
| Third-party license | Follow the provider's application or purchase instructions. The auditor cannot grant access. |
| No permitted access route | Read the cleared findings and a precise account of what remains unverifiable. |

The [local skill](../SKILL.md) contains the instructions, helpers and a fictional trial. Keep private runs separate from the skill. Each adopter controls a separate site or local folder.

Export a portable folder with an `index.html`, stable links to each paper report, an accessible change history, the shareable card and its alt text. Use relative links for local files. No server software, analytics, account or external assets should be required to read the reports. Test the folder offline. A PDF can supplement the HTML. The author can place the folder on a personal website, university site, GitHub Pages or any static host. Leave the choice to the author.

For restricted data, link directly to the authorized custodian's application process when one exists. [Dataverse](https://guides.dataverse.org/en/latest/user/dataset-management.html#file-level) supports access requests. Check [deposit rights](https://about.zenodo.org/policies/) separately. Leave proprietary data with the provider when redistribution is prohibited. No audit workspace, raw output directory or answer file belongs in the public export.

## 7. Record corrections and help the author decide when to contact a journal

Keep an accessible, dated history for each report. Log each verified issue, including minor issues that leave all three scores intact. Identify the original passage or value, what the author would change, what follows for the conclusions and which scores change, if any. Preserve the original assessment and link subsequent versions in both directions. Distinguish an audit clarification, a repaired package and a formal journal correction.

If someone could reasonably draw a different conclusion, extract a different number, reweight a study or implement a different method, alert the author privately. Give the affected use, original and corrected result, consequence and smallest warranted fix. Include secondary results at every overall score. A documented citation is unnecessary. Describe plausible reliance accurately and keep trivial errors in the dated log.

Assess any journal obligation separately using the [journal guide](CORRECTIONS.md). An alert, grade or new methodological preference does not trigger journal advice. For minor issues with intact substantive conclusions, prefer a dated package update unless a verified policy requires further action. Escalate serious reliability concerns privately to the author. Never contact anyone.

## Method and pilot

This independent protocol builds on the [Institute for Replication's Forensic System](https://github.com/I4Replication/AI-audit-protocol/tree/00501a78195bf033a79485b167560c1fc961b2f2) and its [structured robustness approach](https://www.i4replication.org/blog/reproducibility-and-robustness-in-development-economics). It retains evidence checks and adversarial review, adds a separate assessment of inference, and replaces institutional filing with author control over any later disclosure. Follow I4R's [citation guidance](https://github.com/I4Replication/AI-audit-protocol#how-to-cite) and [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/) for adapted materials. These scores represent the reviewers' judgments. They carry no I4R endorsement.

The portfolio design continues the original *Does It Hold Up?* project. Here the scorecard gives separate judgments on robustness and interpretation. The inference questions draw on [Seaboat](https://github.com/schiavone1/seaboat/blob/main/global.R#L9-L46) and [Nosek et al.](https://doi.org/10.1073/pnas.2536736123), whose [summary](https://www.cos.io/about/news/new-paper-proposes-a-framework-for-assessing-the-trustworthiness-of-research) explains when a claim is warranted. The [three R labels have a precedent](https://www.jci.org/articles/view/173750). Here robustness concerns alternative analyses of the same data and rigor concerns the inferences drawn from them.

Pilot the selected papers in one batch when requested. Fix the inventory, central claims and planned checks for each before seeing new results. Run papers separately so one blocked package cannot halt the others. In a new audit, keep previous judgments out of the initial assessment. In a retrospective update, disclose what was already known and date the remaining plan. Afterward compare the claims, scores and reasons with the earlier audit. Private review requires no outside volunteer. Test that a withheld file, a correction or a score change propagates to every affected view. Record disagreements before extending the protocol.

The design uses the separation of execution and verification, precision matching, independent recalculation, bounded repairs and versioned test library from [Xu and Yang (2026)](https://arxiv.org/abs/2602.16733). The scope here includes figures, sample definitions and uncertainty for every main claim. The [design checks](designs.md) require tests tailored to the analysis. Compare terms within their printed locations, never by proximity to a convenient number elsewhere.

The [package checks](package-check.md) adapt inventory, dependency checks, separate repairs and repeated clean runs from [ReproAI Prep by Leo Yang Yang and Yiqing Xu](https://github.com/reproai/reproai). They run locally with the supplied scripts. Neither project is a required installation. See the [maintenance workflow](maintenance.md) for the adaptation of Coppock's work. Credit the methods in the audit record. Distinguish independent implementation from using another project's software.
