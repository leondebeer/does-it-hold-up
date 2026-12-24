# A good-faith audit in one folder

This voluntary self-audit helps authors check and improve their own work. They decide when to pause, resume and share. Fraud detection is outside its scope.

Start with a paper, its appendix and whatever code and data you have. Tell the assistant which files it may use and where to save a private report. An authorized research assistant can run the checks on your behalf. The AI assistant handles the bookkeeping. You review the consequential findings, supply missing context and decide what, if anything, to share.

> Audit the main claims in this paper. Check every place they appear and tell me what changes for a reader. Keep everything local.

No public account, repository, clean folder structure or existing deposit is needed to start. A local command run by a hosted assistant can still expose data through its inputs or outputs. Respect the [access and isolation rules](PROTOCOL.md) before examining materials.

## What gets checked

**Main claims and every occurrence.** Identify distinct substantive claims before inspecting reruns. Search the whole published article and all appendices for every occurrence, including the abstract, prose, notes, captions, figures and tables. Record every restatement, qualification and supporting quantity needed to assess those claims. Read the rendered exhibits. Show what was searched and what could not be inspected. Do not call this an exhaustive archive audit.

Count each main claim once per R. Six printed occurrences of one result mean six checks and one scored claim. A shared mistake may need a single correction covering all six locations. The [three scores](scoring.md) use distinct main claims. Keep supporting evidence separate. Show the full-replication fraction independently. Repeated mentions, minor errors and the number of scripts have no additional scoring weight.

## What the assistant does

1. **Read the paper first.** Identify the authoritative version. Save each claim, its locations, comparison, uncertainty, tolerances and intended checks. For claims of little or no effect, look first for an independent benchmark that fits the outcome, population and time period. Distinguish a design margin from an effect people would care about. If necessary ask the author, label later judgments and show what the interval permits. A power calculation alone cannot define importance.
2. **Start with the original.** Preserve the archive. Run the instructions in a disposable copy. Repeat without caches that should regenerate, retaining required inputs. Record failures. Compare what was printed with what the original and maintained procedures produce. If the original is missing, label the reconstruction. Summarize the starting point in one sentence, including any earlier step that could not be checked.
3. **Follow the data behind each main claim.** Check the unit, repeated observations, joins, ranges, sample restrictions, coding, treatment delivery and denominators even on a match. Investigate related anomalies. Use wider scans only when justified. Recompute critical quantities independently. Test the wording directly, including group differences and claims about persistence, magnitude or precision.
4. **Test meaningful alternatives.** State why each change and each planned combination could matter before inspecting the results. When a coding error is confirmed, run the full plan on the correction. Repeat the affected checks under the old code to show where the mistake matters. Keep those diagnostic runs separate from the robustness judgment.
5. **Challenge your conclusions.** Obtain [two independent reviews](reviewers.md) of each paper in parallel. Send only disagreements to a third reviewer. Also challenge at least one favorable result per paper. Save the evidence that would change the verdict. Identify AI and human roles accurately. Test plausible explanations, ask about remaining gaps and retest.
6. **Handle genuine disagreement.** When two readings of the words would change the verdict, show both, with their evidence and consequences for each score. Explain which fits the text. If neither clearly wins, leave the affected judgment open and show the score range. Never average readings or let a new interpretation erase a factual error.
7. **Return the work one paper at a time.** Privately alert the author if a correction would change a reasonable use, even for a secondary result. An actual citation is unnecessary. Keep every verified issue in the dated record and correct any mistakes by the auditor. Leave a small working package and a clear point to resume.

## When to stop

**Plan both reviews, including a challenge to the best-supported result.** Before fitting, list the distinct main claims, their printed locations, the inputs each depends on and the decisions that can change the answer. Freeze the source versions and plan. Start with the printed comparison and work back to the earliest authorized input. A prepared file can reproduce every coefficient while carrying an error into every model.

- For each consequential transformation write down the rule in words. Check it independently using the source values or a small constructed example. Include every reachable branch, defaults, missing or impossible values, boundaries, units, timing, denominators and treatment delivery as applicable. Test negative cases. For a multi-period rule put a single event at each edge. For a classification test what a blank or skipped answer becomes. Compare row membership and missingness as well as totals. A different estimator using the same stored variable does not check its construction.
- Use the [required design checks](designs.md) before and after fitting. Permit at most three automated repair attempts per issue across all revisions, each on a fresh copy with a dated diff and outcome. Stop earlier if a proposed fix could change the scientific question. Ask about the unresolved cause and retain the evidence. Never use the limit as a reason to repeat successful runs.
- Enter every discrepancy as soon as it appears. Trace it to the responsible step even on a favorable result. When new inputs become available, revisit earlier limitations and unmatched cases first. Preserve the original and show a paired repair. A plausible explanation without a discriminating test remains a hypothesis.
- Give both reviewers the claims and sources before revealing earlier grades or feedback. Verify consequential decisions and one favorable finding. Ask one targeted question about a remaining material ambiguity after exhausting local evidence. Record explicit limits, their implications and what would resolve them. Ask once for the same missing input.
- Stop after the planned checks, the challenge and the package replay even if nothing changes. Keep the first results, errors by the auditor, amendments and unsuccessful searches. Reopen only affected checks for new evidence, a specific discrepancy, a changed input, a defective test or an agreed protocol revision. Date the reason before refitting. Show all defensible readings. Never select a run by result.

The assistant handles the [trace records](evidence.md#input-checks) in the same private folder as the occurrence record. Report coverage and limits separately from points. A clean run cannot certify that no errors remain.

## Two questions for every correction

- **What should a reader believe now?** Explain whether the conclusion holds as written, needs narrowing or falls away. Name the specific change in direction, magnitude, certainty or scope.
- **What should someone using this result change?** Identify the number, uncertainty, subgroup, interpretation or citation that would need updating, even when the headline survives. Distinguish a possible use from documented reliance.

For example, correcting a standard error can preserve a ranking and change a meta-analysis weight. A reported group comparison may become suggestive even if the two group estimates reproduce exactly. A preferred new estimator belongs in robustness unless the paper misdescribed what was done.

## What the author gets

- **A private dashboard** showing how many main claims fully replicated across the selected papers, summary dots by status and the [grades](scoring.md) for the three checks and overall. Link each solo title to its results and each result to the evidence. Include coauthored work in the group totals only. Keep raw points and counts of planned, checked and open occurrences in the private ledger. Record the inclusion rule, omissions, date, version and review roles. Identify existing-data self-audits accurately.
- **A paper report and dated change log.** Show printed, original and maintained results together. Generate revised numbers from current outputs. Include stable issue IDs, location, explanation, both reader answers and the shortest way to check each material finding. Record already corrected items and whether the fix reached every repeated statement. A private alert and advice about journal contact are separate decisions. See [corrections](CORRECTIONS.md).
- **A small private package.** Build a first package from permitted sources or a maintained update linked to the untouched deposit. Use a single command and short [README and access guide](package.md). Compare two clean runs and disclose which results another researcher can verify. If blocked, identify the untested part and the precise next step. Preserve earlier releases.
- **A dated scorecard.** Prepare the interactive HTML and PNG with an embedded description from reviewed fields. Keep the scorecard on one Letter page and allow the errata to run longer. [Sharing](sharing.md) is a separate author decision.

## Where the method comes from

Adapted from Alexander Coppock’s [Active maintenance guide](https://active-maintenance-aec.github.io/guide/) and its [archived version](https://doi.org/10.5281/zenodo.24289791). The guide is released under CC0. It supplies a model for the publication-first inventory, original and maintained runs, second check and computed errata. This workflow narrows coverage to main claims and all their occurrences, and adds separate robustness, inference and reuse judgments. The underlying audit credits are in the [protocol](PROTOCOL.md). No endorsement is implied.

[Implementation details for the assistant](evidence.md)
