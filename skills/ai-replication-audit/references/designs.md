# Design checks for each paper

The assistant keeps the private [input records](evidence.md#input-checks). Use this command pair for every numerical audit. It expands the plan and calls `check_trace.py` internally. It reads JSON only. It cannot detect an undeclared design, execute a model, authenticate evidence, assign points or authorize release.

## Before fitting

Read [the catalog](../assets/designs.json) against the paper **and** analysis code. Cover every claim with `core` and every applicable design. Include `contrast` for claims about differences and `null` for claims that rule out meaningful effects. Use `custom` for uncovered features. Every claim needs `core` and at least one additional design. Even for a simple description, if no specialist category fits, specify a `custom` check of the actual quantity, such as a hand count on a small example with known exclusions. Give each consequential input a test. Share a test across claims only for the same calculation. Reconcile these IDs with the occurrence plan. A fresh reader checks for omitted designs and branches before sign-off.

Prepare `trace-plan.json` beside the dated occurrence map `plan.json`. The checker compares the paper ID and the full set of main claim IDs across the two plans before and after fitting. Use one stable paper ID, the source version and the actual audit date. Use C1, C2 and so on throughout a new audit.

```json
{
  "paper":"Fiction","version":"1","revision":1,"date":"2026-10-01","main_claims":["C1"],
  "tests":[{"id":"period","claims":["C1"],"input":"annual flags",
    "rule":"Any flag in the four eligible years","designs":["core","window"],
    "widths":[4],"any_event":true,"cases":["boundary change"]}]
}
```

Run `python -B scripts/check_designs.py trace-plan.json` from the skill folder with actual private paths. Copy assets/designs.json unchanged next to the dated trace plan. Save the required case IDs and prompts and the plan digest. The digest includes the catalog. The checker adds experiment checks for conjoint and regression checks for IV. The `cases` list adds paper-specific tests. Keep earlier evidence separate.

## When a method is unfamiliar

Start with what the paper claims. Identify the feature that might break that claim, which judgments depend on it and an independent way to check. Decide in advance which observations would support or dispel the concern. Ask for specialist help when the correct test or benchmark is uncertain. If a new concern emerges after fitting, keep the original results and add the test in a dated revision with the reason for reopening.

Add a test like this one alongside the core checks. In this fictional study, the paper promises accurate predictions for articles from **new publishers**. The classifier remembers a publisher's label and predicts zero for an unfamiliar publisher.

```json
{
  "id": "publishers",
  "claims": ["C1"],
  "dimensions": ["robustness", "rigor"],
  "input": "Training and test documents",
  "rule": "The test set contains only unseen publishers.",
  "designs": ["custom"],
  "custom": {
    "threat": "Memorizing publisher identities may inflate accuracy.",
    "independent": "Hold out entire publishers and count correct labels by hand.",
    "benchmark": "Train on publisher 1 with label 1. Predict for publishers 1 and 2.",
    "expected": [1, 0],
    "decision": "If accuracy falls to chance, limit the claim to familiar publishers. If accuracy holds on new publishers, the split does not explain the finding."
  }
}
```

In `custom.benchmark`, test a known case with a contrasting example and use the frozen `expected` result as the second element of `pair`. In `custom.challenge`, compare the study result with the independent check. Give counts, values or specific labels. In the [fictional test](../scripts/test_designs.py), accuracy falls from 20 of 20 to 10 of 20, the chance level in the balanced test set. This would be major for a claim about unfamiliar publishers. A claim restricted to later articles from familiar publishers may still hold. Explain the consequence in the author's review and use the usual decision rules.

## After checking

Keep `checks.json` beside `plan.json` and `trace-plan.json`. Run `python -B scripts/check_designs.py trace-plan.json trace.json` after collecting the results. The checker validates the returns against the occurrence plan and gives each reviewer the same three [identifiers](reviewers.md#transfer-the-right-identifiers) under `review_inputs`. Save the summary. An exit of 0 means the declared checks have dispositions, 1 flags blocked evidence and 2 flags unfinished work or invalid records. “Covered” says nothing about the quality of the tests or undeclared threats. A resolved defect can remain consequential. Read every finding before scoring.

- In `trace.json` include `plan_sha256`, `starting_point`, `favorable_review`, `consequential_review`, `checks`, `anomalies` and `attempts`. Begin the last two lists empty. See [working fictional records](../scripts/test_designs.py).
- Return one check per test `id` and generated or added `case`. Include `status`, `finding` and `evidence`. For completed checks include `independent` and `pair` with the original and independently computed summaries in that order. Use numbers, short labels or vectors. Preserve full outputs separately. For exact agreement use `verified`. For a justified difference use `explained` with `effect`. For a correction use `repaired` with `effect` and `paired` linking old and corrected outputs. Include `follow_up` for `open` or `blocked` checks. Never fabricate values to close a case.
- For `window` declare all `widths` and whether the target is a binary `any_event`. In `window.positions.N` test a single positive signal just before, at each position, just after, then no signal. A four-period binary target should give `[0,1,1,1,1,0,0]`. For `survey.missing` supply each vector in valid, skipped, refused, blank and invalid order. Use synthetic probes when a code never occurs, documenting its relevance. Never include individual responses.
- For `contrast` state whether the estimand is a simple `difference`. If true, in `contrast.direct` give two [difference, SE] vectors and the independent fit's `estimates` [left, right] and `vcov` [left variance, covariance, right variance]. The checker recomputes left minus right and the square root of the sum of variances less twice the covariance. Use unrounded inputs. For other contrasts, compute the target and uncertainty independently with the appropriate method. Keep the design sensitivity check even on an exact match.

## Unresolved questions

For each test, list the affected `dimensions` using `reproducibility`, `robustness` and `rigor`. This list is required for custom tests and defaults to all three for other tests. For every missing, open or blocked check, keep the affected judgments open. The summary lists them under `open_judgments`. Record `null` for those points. Ask a specific question about the missing evidence. A blocked test alone never establishes failure.

If a remaining uncertainty can affect fewer judgments than the test as a whole, specify `open_dimensions` on its anomaly and explain why in `scope_reason`. Use an empty list only when the gap cannot change any judgment. Both reviewers must check that reasoning. The evidence gap remains in the record. For a full review the scoring command requires `trace-plan.json` and `trace.json` beside `plan.json`. It rechecks the design files, [independent reviews](reviewers.md) and open judgments. For an earlier ledger without a trace, preserve the original scope and identify the [historical import](scoring.md#earlier-records).

## Repairs and resumption

Link every nonverified check by `issue` to an anomaly with `id`, `test`, original `signal`, `status` (open, blocked or resolved) and `resolution`. Resolved issues require `evidence`. Keep a record of the first failure. For each automated technical repair append `issue`, `date`, `cause`, `change`, `evidence` and `result` (failed or recovered) to `attempts`. Preserve originals. Stop on recovery or after three automated attempts per issue across revisions. Ask about a remaining gap. Document `manual_review` if resolving after a failed final attempt. Changes to scientific assumptions belong in the analysis comparison.

Reopen only for [documented reasons](maintenance.md#when-to-stop). Preserve every dated folder. Increment `revision`, add a new `date`, `reason` and `previous_sha256` using the preceding summary's `trace_sha256`. Append `--previous prior-plan.json prior-trace.json` to both commands. The checker reads designs.json beside the older plan and verifies it against the earlier digest. Do not overwrite it with the current catalog. Keep all previous claims, cases, discrepancies and attempts. Reuse unaffected evidence with dated references. Archive the original skill version with the review. When migrating from an incompatible earlier format, validate it using its saved software. Start a linked baseline with all earlier discrepancies in `carry` when the schema cannot be read directly. The checker can enforce continuity only for records supplied to it.

For maintainers, turn recurring faults into general catalog cases with both clean and faulty tests. Review changes, bump the catalog version and document scope. Run `python -B scripts/test_designs.py` and `python -B scripts/trace_demo.py` on every release. Passing synthetic cases establishes no detection rate on real papers.
