# Does It Hold Up?

**Working from publications alone?** Use the [private Journal rules](references/sharing.md#private-journal) and [check selected statistics](references/statistics.md) against the printed results. Leave reproduction and new robustness tests open. The numerical grades below apply only to the full self-audit.

## How the self-audit works

This self-audit uses a study's original data to assess each main claim in a quantitative social science paper.

**Good faith applies to all three checks.** Start with the strongest reading the paper's wording and design reasonably support. If a result differs, check for a straightforward explanation and try the smallest documented repair that preserves the research question. Give favorable and unfavorable evidence the same scrutiny. Explain what still holds, what changes and what remains uncertain.

| Check | Question |
|---|---|
| **R1 · Reproducibility** | Can someone recover the published result from the original materials? |
| **R2 · Robustness** | Does the result hold under other reasonable ways of answering the same question? |
| **R3 · Rigor of inference** | Does the evidence support the conclusion the paper draws? |

Two reviewers assess the evidence independently. A third resolves disagreements. **The author has the final say on what to share.**

The audit starts as a private working record. It cannot and does not aim to establish whether the data are genuine or determine anyone's intent.

## 1. Define the scope

Start with an author's ORCID, a publication list or folders the author selects. Verify authorship and match each published version to its appendix, corrections and data deposit. Before assessing results, record the date, which papers qualify, any exclusions and whether the collection includes coauthored work. List missing materials and identify any results already known to the reviewers.

Check permissions separately for reading files, running code, AI access, sharing results and redistributing code or data. Before inventory, check whether a local or hosted assistant may read or index the files. Preserve the originals. Inspect unfamiliar code and run it on a separate copy isolated from credentials, other files and the network.

If AI access is restricted or unclear, an authorized researcher runs the analysis outside the assistant’s reach and screens the results before sharing permitted summaries. Continue with the other checks.

## 2. Identify the main claims and plan the tests

**Would removing or reversing this finding change the paper's main answer?** If so, record the claim once. Save its exact wording, population, comparison, outcome, units, period and the quantity being estimated. Check every place the claim appears, including figures, tables, notes and appendices. A supporting result affects the grade only to the extent that a main claim depends on it.

Before rerunning the analysis, list the expected results, acceptable rounding differences, alternative analyses and what would change the conclusion. Start with the three checks in section 3. Add tests for the assumptions the study relies on. Section 4 covers special cases and gaps in the plan. Save the dated plan, test list, data and software versions. Explain and date additions so reviewers can distinguish planned tests from follow-up work.

## 3. Apply three checks to each main claim

### R1 · Reproducibility

Follow the original instructions. State whether the analysis starts with raw data, a prepared file or published figures. Match each estimate to the correct model, sample, unit and measure of uncertainty. Check whether differences between figures, tables and text reflect different analysis samples or handling of missing data. Keep unexplained differences open for verification. Compare results at the precision the paper reports. Even when the numbers match, independently reconstruct critical calculations and check exclusions, missing values, denominators, variable definitions and how the data files were combined. Reproducing a calculation can reveal that it measured something different from what the paper described.

### R2 · Robustness

Identify choices that could plausibly change the answer. Where feasible, try two or three consequential alternatives, first separately and then in combinations justified in the plan. Compare estimates and intervals in the same units. A change in statistical significance alone tells little about the size of the difference. Treat a change of population, intervention or outcome as a separate research question.

Explain which choices change direction, size, precision or the practical decision. Use the planned criterion for a consequential difference and show the uncertainty. An estimate can be sensitive even when the researchers made reasonable choices and described the uncertainty accurately.

### R3 · Rigor of inference

Independently locate the most prominent claim, supporting result and strongest relevant qualification in the Discussion, Limitations or recommendations for future research. Keep their page references together. Distinguish what the authors propose to test next from what they claim to have established. Credit honest qualifications and clearly marked conjecture. If a headline or recommendation still overreaches, identify the exact wording and explain how the reader’s takeaway changes. Do not charge for the same sensitivity again under rigor when the authors already draw the appropriate conclusion. Evaluate the evidence available at publication and keep later evidence separate.

Compare the paper's exact words with what the design can establish about the population, time period, size and cause of an effect. Check precision and statistical power. Test comparisons directly, accounting for any dependence between estimates. A statistically significant estimate in one group and an insignificant estimate in another can be consistent with no difference between them. Give the strongest defensible reading of the paper and explain the smallest change needed to make the claim accurate.

Where a preregistration exists, compare the planned and reported analyses. Check whether consequential departures or omissions change the conclusions by running the prespecified analysis where feasible.

## 4. Handle special cases and gaps in the plan

### Claims of little or no effect

Before examining estimates, look for independent evidence of what size of effect would matter for this outcome, population and period. Record the source, direction and units. Compare the uncertainty interval with that threshold. The minimum detectable effect describes the study's sensitivity. It cannot establish what matters in practice. If no threshold has adequate support, show how the conclusion varies across plausible values and leave any judgment that depends on the threshold open.

Distinguish a study that found no clear effect from one that rules out a meaningful effect. If the interval still includes an effect large enough to matter, say so. Judge how much this qualification changes the paper's actual claim.

### Technical repairs

Preserve the first run, including failures. Record each repair on a fresh copy and identify any reconstructed steps. To limit repeated changes to the code, stop automated repairs once the problem is fixed or after three attempts per issue across all revisions. Stop sooner if a change could alter the research question. Refer unresolved problems for manual review. If a correction changes the analysis, compare the original and corrected calculations under the same alternatives. Assess robustness using the corrected analysis.

### Unfamiliar methods and unexpected concerns

When the planned tests miss a problem, answer these questions before running a new analysis.

1. Which main claim and which checks could the problem affect?
2. What might have gone wrong, and what observation would rule it out?
3. What independent calculation, source or comparison could test the explanation?
4. Can the test distinguish a known correct example from one with the suspected error?
5. Which results would leave the claim intact, narrow it or overturn it?

If the test requires unavailable data or expertise, identify what would resolve the question. Mark the affected check **Open** if the missing evidence could change the judgment. Otherwise explain why it would make no difference. Before reusing a new test in other studies, check it on fictional examples with and without the error.

## 5. Compare independent reviews

Give both reviewers the same plan and authorized evidence. Have them work in parallel without seeing each other's conclusions, prior grades or the author's preferences. Identify human and AI reviewers and record any calculations they share. A shared calculation counts as one calculation.

Each reviewer assesses every main claim on all three checks, examines proposed corrections and independently verifies at least one favorable result when available. Each identifies the most important test the plan might have missed or explains why the plan suffices. Both record their reasons, concerns and provisional scores using section 7 before the author responds.

A third reviewer examines only disagreements. These include concerns raised by one reviewer and conflicting interpretations that happen to receive the same score. The third reviewer gives an evidence-based reason for accepting, revising or dismissing each disputed finding. If the evidence cannot decide, preserve both readings and mark the check Open. Mark the review incomplete if a second independent assessment is unavailable.

## 6. Ask the author about corrections

Show the published claim and location, why the audit checked it, what the evidence shows and how the conclusion changes. Identify every applicable check. Classify each issue by its effect on the claim, regardless of how much work a correction takes.

| Assessment | What it means | What the author sees |
|---|---|---|
| Holds up | The evidence supports the claim. | No response required. The author can flag an issue. |
| Labeling error | A heading, caption, unit, copied value or rounding error has an unambiguous correction. The analysis and interpretation stand. | An automatic entry in the draft errata that the author can flag or withhold. |
| Minor issue | A correction requires judgment. The main conclusion stands. | The finding and proposed correction for review. |
| Major issue | The problem materially changes whether a main result can be recovered, survives alternatives or warrants its interpretation. | The affected claim, what changes and the proposed correction for review. |

Ambiguous labels require review. A flag puts an entry on hold. For a new analysis, figure or table, run the correction or verify a matching prior result. Show the original and revised results side by side before asking the author to approve the correction.

First ask whether the author agrees with the finding in light of the evidence. After agreement, ask whether to include the proposed correction, if there is one. A written qualification leaves the second question optional and the item private until resolved. Corrections that require judgment need explicit agreement at both steps.

**If the author declines either the finding or the correction, both stay private.** Apply that choice to every reader file, including summaries and code edits. Tell readers how the author selected the material.

Preserve earlier responses and reopen affected questions when evidence or proposals change. Reassess a grade only when new evidence or a better-supported interpretation warrants a change. Record the reason and date privately. Alert the author privately to verified errors that could affect how others use a result, including a secondary finding.

## 7. Record the three assessments

Report one judgment and the supporting evidence for each check. **Reproducibility** can be Reproduced, Qualified or Not reproduced. **Robustness** can be Robust, Robust with qualifications, Sensitive or Unstable. **Rigor** can be Supported, Qualified or Unsupported. Use **Undetermined** for any check missing decisive evidence. A legitimate difference between analyses can coexist with a supported interpretation.

For robustness, distinguish a finding that survives the planned tests from one that survives within a stated limit, one whose important features depend on the analysis, and one for which credible analyses give incompatible answers. Explain which assumption matters. Resolve different descriptions even if the reviewers assigned identical points.

**Private diagnostics.** Keep the following points, averages and historical replication marks in the private record only. They are provisional reviewer judgments. Never infer a descriptive assessment from a cutoff or use combined labels in reader reports.

For each main claim, assign one of the listed point values to each check. Explain the judgment using the evidence. An issue's label, the work a correction takes and the availability of a public replication package carry no automatic point values.

**Labeling errors.** If the underlying calculation reproduces exactly and the interpretation stands, record the correction without deducting points. Give 100 for reproducibility if this is the only issue on that check. Assess any other issues separately.

| Grade | Individual points | Minimum average | What survives on this check? |
|---|---:|---:|---|
| A | 100 or 95 | 94 | At 100 the finding holds as stated. At 95 a technical repair, ordinary estimation variation or a small clarification leaves the answer intact. |
| A− | 90 | 89 | A documented correction, reconstruction or limitation leaves the central answer intact. |
| B | 80 | 79 | A meaningful qualification leaves most of the answer intact. |
| C | 70 | 69 | A narrower finding survives a substantial correction to strength, scope or certainty. |
| D | 60 | 59 | Only part survives. A key comparison fails, reverses or lacks a direct test. |
| F | 40 or 0 | 0 | At 40 little support remains. At 0 the evidence overturns the central answer on this check. |
| Open | N/A | N/A | Decisive evidence or a resolution is missing. |

**Averages.** Average the three checks for each claim. For each paper, average the main claims on each check, then average those three scores. Give each paper equal weight in a collection. Use unrounded values at every step. An unresolved check leaves the affected averages Open. Record the possible range privately by substituting 0 and 100 for missing scores.

**Letters.** For an average, use the highest grade whose minimum the mean reaches. The minimum averages in the table already include the one-point allowance. Apply it only when displaying a letter.

**Legacy replication marks for private comparisons.** Each dot describes one claim tested with the original data. Apply the first matching rule.

1. **Not replicated** if any score is zero.
2. **Open** if any check is unresolved.
3. **Fully replicated** if all three scores reach 80.
4. **Partially replicated** in all remaining cases.

Count each main claim once, including open claims. A strong average can coexist with a partial replication because the dot requires all three checks to meet the threshold.

## 8. Prepare the files for the author

Prepare all files from the same reviewed evidence and decisions. Keep the full record and revision history private. State the scope, date and method version in the report and identify who performed the checks. Include only material the author approved for readers.

- **Scorecard and dashboard.** Present the three descriptive assessments side by side. Count main claims within each check and link each visible result to its evidence. Withhold an assessment if its supporting explanation is private. Keep every claim in scope. Include coauthored work only in the aggregate and check what a reader could deduce by comparing totals. Offer a solo-only export where necessary.
- **Errata.** Date each paper's errata. Say which main findings hold and what needs qualification. Define reproducibility, robustness and rigor of inference in plain language. List major issues first, then minor issues, then labeling issues. Name the checks affected by each issue. Give the original claim and location, the problem, the correction and its consequence. Keep grades and review history separate.
- **Replication materials.** Use **Replication** for a first package assembled from author files and **Updated replication** for a revision of a verified public deposit. Include permitted originals and mark minimal edits in the original programming language. If reuse rights are unclear, link to the source where possible and include only changes cleared for sharing. Omit restricted data. Document access, file versions, gaps in historical coverage, software and how to rerun the analysis. Test twice in fresh copies and compare results with the audit. Identify any steps that could not run.

Check prose, tables, figures, code, embedded data and attachments for unintended disclosures. Check that the final files match the reviewed copies. Obtain the author's approval of the exact files and omissions for each paper and for the collection. Sharing files or contacting a journal requires separate permission.

## Sources and adaptations

*Does It Hold Up?* defines its own reviewer roles, author approval process, grading scale and replication marks. The sources below informed the method. Citing them implies no endorsement of the grades.

- **Tracing claims and corrections (section 2).** [Alexander Coppock's work on active maintenance](https://alexandercoppock.com/coppock_2026.pdf) and [the accompanying guide](https://active-maintenance-aec.github.io/guide/) inform the checks of every published occurrence and the preservation of original and revised runs.
- **Reproduction and robustness (section 3).** The distinction between [recovering a result and testing alternatives](https://www.bitss.org/introducing-the-institute-for-replication-improving-credibility-through-reproductions-and-replications/) and the approach to [structured robustness checks](https://www.i4replication.org/blog/reproducibility-and-robustness-in-development-economics) come from the Institute for Replication.
- **Independent checks (sections 3 and 4).** [Xu and Yang](https://arxiv.org/abs/2602.16733) inform the separation of running code from verifying results, precision checks, independent calculation, limits on repairs and reusable tests for different designs.
- **Rigor of inference (section 3).** The [Seaboat questions](https://github.com/schiavone1/seaboat/blob/main/global.R#L9-L46) and [Nosek and colleagues](https://pubmed.ncbi.nlm.nih.gov/41632849/) inform the assessment of validity and inference. The [Journal of Clinical Investigation](https://www.jci.org/articles/view/173750) also uses the three terms. This audit defines them as shown in the opening table.
- **Reviewing findings (section 5).** The [Institute for Replication's AI audit protocol](https://github.com/I4Replication/AI-audit-protocol/tree/00501a78195bf033a79485b167560c1fc961b2f2) informs the requirement to challenge a finding and verify its consequences and remedy. The adaptation uses two parallel reviews and a third for disagreements. The original protocol carries a [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/). Its [citation instructions](https://github.com/I4Replication/AI-audit-protocol#how-to-cite) credit Barbarioli and colleagues, Brodeur and colleagues, and the institute's study of AI-assisted reproduction.
- **Replication materials (section 8).** [ReproAI Prep](https://github.com/reproai/reproai) informs the inventory, repairs on copies and repeated runs. Package documentation follows the [Social Science Data Editors' README guide](https://social-science-data-editors.github.io/template_README/).
