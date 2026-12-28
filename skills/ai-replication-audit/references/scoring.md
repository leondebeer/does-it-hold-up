# Descriptive assessments and private diagnostics

## Descriptive assessments

Choose the words from the evidence before considering points. Give one explanation per check. A small caption correction that leaves the analysis intact is consistent with Reproduced. Do not infer intent from any assessment.

| Check | Descriptions |
|---|---|
| Reproducibility | Reproduced if the reported calculation is recovered, Qualified if a substantive restriction or reconstruction is needed, Not reproduced if verified evidence shows the result cannot be recovered. |
| Robustness | Robust when the finding survives defensible alternatives. Robust with qualifications when the central answer holds within a specific limit. Sensitive when direction, magnitude, precision or a practical decision materially depends on a choice. Unstable when credible alternatives support incompatible answers. |
| Rigor | Supported when the claim fits the evidence, Qualified when it needs narrowing, Unsupported when the evidence cannot justify the stated conclusion. |

Use **Undetermined** and null points for a check that depends on unavailable evidence or an unresolved disagreement. A blocked rerun alone cannot establish failure. Keep the same three positions in the review, ledger, description and scorecard. Earlier records without descriptions show **Not classified** for known scores. Never guess a classification from the number.

For each new main claim include an `assessments` array in both the private ledger and the reviewed card extract. Copy the final reviewer descriptions in reproducibility, robustness and rigor order. For example, `["Reproduced", "Sensitive", "Supported"]` can describe a result whose magnitude depends on a model choice that the authors clearly acknowledge. A different description at the same score is a disagreement.

## Private scoring only

Use the [reconciled judgments](reviewers.md) for a new full audit. The remaining numerical rules preserve comparability with earlier private ledgers. Do not publish letters, overall marks, point thresholds or fractions of claims labelled replicated. The public card counts each main claim once within each separate check.

## Score each main claim once per question

Before seeing the results, record the distinct main claims, supporting claims, evidence needed, tolerances and planned alternatives. Repeated wording, extra specifications and table cells earn no extra weight. Retain the evidence judgments, references and explanations for every deduction. Assign points directly from evidence for each question. A categorical label alone cannot determine the points.

**Labeling errors.** If the underlying calculation reproduces exactly and the interpretation stands, record the correction without deducting points. Give 100 for reproducibility if this is the only issue on that check. Assess any other issues separately.

For example, suppose both the analysis and the main table give an eight-point gap, but the appendix caption says seven. Correct the caption and give full credit for that calculation. If the discrepancy involves a different sample or a different comparison, establish which result the paper supports before scoring it.

Choose one of the listed point values for each check. For an average, use the highest grade whose minimum the unrounded mean reaches.

| Grade | Individual points | Minimum average | What survives on this check? |
|---|---:|---:|---|
| A | 100 or 95 | 94 | At 100 the finding holds as stated. At 95 a technical repair, ordinary estimation variation or a small clarification leaves the answer intact. |
| A− | 90 | 89 | A documented correction, reconstruction or limitation leaves the central answer intact. |
| B | 80 | 79 | A meaningful qualification leaves most of the answer intact. |
| C | 70 | 69 | A narrower finding survives a substantial correction to strength, scope or certainty. |
| D | 60 | 59 | Only part survives. A key comparison fails, reverses or lacks a direct test. |
| F | 40 or 0 | 0 | At 40 little support remains. At 0 the evidence overturns the central answer on this check. |
| Open | N/A | N/A | Decisive evidence or a resolution is missing. |

Record unresolved checks and what would decide them. An open judgment has no assigned points. A blocked run alone cannot justify zero. Keep the original run separate from any repair and document consequential discrepancies even when the score is high.

## Separate evidence from process

Add a new score only when evidence or the defensible interpretation changes. A file starting point, absence of a public package, quantity of tests, review effort or private reuse alert has no automatic point value. Count one underlying claim once. Diagnostic runs of a known error illustrate its consequences. Use the corrected analysis and its defensible alternatives for robustness. Keep any resulting interpretation limit under rigor.

When two plausible readings would earn different judgments, show the consequences of each alongside the text. Explain which reading is best supported. If neither can be preferred, leave that dimension open and use the bounds below. Do not average alternatives. An exact replay of faulty code establishes a historical match. Score the claim against the quantity the paper says it measured. A documented fix that leaves the answer intact can earn 90 on reproducibility. Check robustness and rigor separately. A correction that materially narrows the numerical finding warrants partial credit even on a perfect replay. A demonstrated factual error remains documented. A retrospective comparison carries forward prior points with their original scope until new evidence warrants a dated change. Never present incomplete new checks as having passed.

## Averages

The minimum averages in the table already include a one-point allowance. A mean of 79 earns B and 78.99 earns C. The allowance affects only the letter displayed for a mean. It leaves individual judgments, further calculations and replication marks unchanged. The calculator records the mean, its strict letter, the displayed letter and whether the allowance changed that letter.

- **Result.** Average its three scores with equal weight.
- **Paper.** For each check, average the scores of all main results, counting each once. Overall is the mean of those three averages.
- **Group.** Average the unrounded paper scores for each column. Each paper counts equally, even if one has more results. Calculate the group before limiting the list of titles.

## Private replication marks

Apply the first matching rule to the three scores for a result. Keep all four categories private.

| Scores | Outcome |
|---|---|
| At least one zero | Not replicated |
| At least one open check, with no zero | Open |
| At least 80 on all three | Fully replicated |
| All positive and known, at least one below 80 | Partially replicated |

The threshold is fixed. A result with 100, 80 and 60 earns a B overall but counts as partially replicated because rigor falls below 80. Keep that qualification visible. Count every main result once in the denominator, including open results. Pool the result counts across papers in the audit record. A paper with more results contributes more claims to that count. Each paper keeps the same weight in the average grade.

## Incomplete evidence

Record the assessed count and total for each check and keep all eligible papers. Mark a grade **Open** if any input is missing. Keep the possible range in the private record. A mean of assessed scores alone is provisional. If a whole check is missing, omit its provisional mean and the provisional overall mean. Show "Awaiting evidence" when all scores are missing.

To compute bounds, replace missing values with 0 for the lower limit and 100 for the upper limit, using the same weights at every level. These are bounds on scores. Report statistical uncertainty separately. The minimum full count is the confirmed count. For the maximum, add only open results whose known scores all reach 80. For example, 90, 60 and an open check can never count as full. A zero settles the replication outcome, even if a different check and the overall grade remain open.

Save the previous version, evidence links and reasons for every change. When comparing editions, identify any change to the counting rule separately from a change to the evidence. A point score expresses reviewer judgment and cannot tell readers the probability that a paper is true.

## Worked example

Three fictional results earn reproducibility scores of 90, 80 and 80. The average is 83.3. Robustness averages 86.7 and rigor 73.3. The paper earns a B overall (81.1). The first and third results reach 80 on all three checks. The second earns 60 on rigor, so the private calculator records two full results and one partial result.

For a real audit, create `claims.json` beside `links.json`. Give each paper its stable `id`, the relative path to its frozen `plan.json`, and an ordered list of distinct claims. Keep that paper's `checks.json` beside its plan. The following example illustrates the numerical part of the format. Use the [reviewed example](../scripts/review_demo.py) to generate a complete working set. List papers newest first. The separate [card extract](sharing.md) needs a verified `authorship` value for each real paper. The three points are reproducibility, robustness and rigor of inference, in that order. Use `null` for an open judgment. Omit `marks` from new records. Keep reasons and references in the full private ledger.

```json
{"papers":[{"id":"Example","authorship":"solo","plan":"example/plan.json",
  "reviews":["example/a.json","example/b.json"],"claims":[
  {"code":"C1","main":true,"points":[90,90,80]},
  {"code":"C2","main":true,"points":[80,80,60]},
  {"code":"C3","main":true,"points":[80,90,80]}
]}]}
```

From the skill directory, run `python -B scripts/score_points.py claims.json` to print the private scores, bounds, grades and counts as JSON. The [reader scorecard](sharing.md#scorecard-content) uses the reviewed descriptions and claim counts.

The calculator compares the plan digest with the returns, matches each paper and its exact main claim IDs, then reports occurrence coverage. A claim without any returned occurrence stays open for reproducibility. A returned occurrence alone cannot establish that all the evidence supports the score. Review the full evidence before assigning points.

New audits default to `review_mode` of `full`. Keep `trace-plan.json` and `trace.json` beside each paper’s `plan.json`. [Link both reviews and any adjudication](reviewers.md) in the paper's `reviews` list. The calculator checks every point against the resolved judgments. A missing second review or missing design record leaves the review incomplete. Keep that status visible until the work can be verified.

## Earlier records

Preserve the original ledger and reviews. To reproduce an earlier report, use its original calculator. In a separate copy of an older ledger that lacks both design records and independent reviews, add `"review_mode": "historical"` beside each relevant `plan`. Document which checks were actually performed and mark the independent review as unverified. Use `"review_mode": "demo"` only for a [fictional illustration](../scripts/demo.py) without those records. Do not use either exception for an incomplete new audit. The calculator still requires the occurrence plan, returned evidence and compatible scores. The current calculator stops if it encounters 75 or 65 as an individual judgment. Both remain possible averages.

For an explicit comparison on the current scale, create a separate dated copy. After confirming the original rubric, change only individual C judgments from 75 to 70 and D judgments from 65 to 60. Apply this mapping to the copied reviews, any replacement judgments, the ledger and the scorecard inputs. Reconcile the two copied reviews again and verify any third review against their new digest. Preserve the evidence and original decisions. Recalculate the averages and record changes caused by the scale separately from any reassessment of the evidence.

For older ledgers, an optional single `marks` entry records only the historical reproducibility judgment. The calculator checks it against the first score (Y for 90, 95 or 100, N for 80, 70, 60 or 40, F for 0 and O for an open score). Resolve discrepancies against the original record. The calculator derives the new replication outcome from the three scores independently of that entry.
