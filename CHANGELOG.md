# Change log

## Fork updates

- **Statistical checks in Journal.** Recalculate selected results from transcribed publication figures with an optional base R script. Account for rounding, missing responses, significance thresholds and the type of correlation. Filter by check outcome and open the paper to see its source and interpretation. Claim ratings stay separate. [Try the fictional example](skills/ai-replication-audit/references/sharing.md#build-and-check-the-offline-page).
- **Journal for published evidence.** Browse a private collection by first authorship, citation rank or review outcome. Each APA 7 reference opens the evidence behind its claims. The overview stays fixed while you search and filter. See the [fictional dashboard and decision chart](README.md#journal-at-a-glance).
- **Coverage.** Count overlapping papers once. Keep summaries without scored claims separate from references awaiting full text. Download the latter with their available DOIs.
- **Fair interpretation.** Read the authors’ discussion, limitations and future research together. Check missing responses and analysis samples before flagging discrepancies. Keep reporting questions and comparisons with meta-analyses separate from claim counts.
- **Full self-audit.** Show reproducibility, robustness and rigor of inference separately. Keep the numerical grades and legacy replication thresholds in the private ledger. A change in statistical significance alone does not determine robustness.

## 0.1.1

- The dashboard now follows your device’s light or dark setting. Choose Light or Dark under Display to override it. Printed scorecards and PNGs keep their white background.

## 0.1.0

- Compare preregistered and reported analyses under rigor of inference.
- Freeze the evidence before two independent reviews. A third reviewer examines only disagreements. Leave unresolved checks Open. Identify earlier audits with undocumented reviews.
- Keep the author's decisions private. A refusal covers both the finding and its proposed correction. Reopen affected questions when their evidence changes. Save navigation independently.
- Score each main claim on reproducibility, robustness and rigor of inference. Use 70 for C and 60 for D. Apply the one-point allowance to averages. Keep earlier scores with the original rubric.
- Record verified labeling errors without deducting points when the calculation reproduces exactly and the interpretation stands.
- Show plain letters and replication marks on the one-page scorecard. Link each solo result to its evidence and include coauthored work only in the collection totals.
- Start dated Markdown and PDF errata with the main findings. Identify the relevant checks for each major, minor and labeling issue. Allow tables to continue across pages.
- Preserve native scripts. Use `Replication/` for a first package and `Updated replication/` for revisions of a verified public package. Record manually checked files and technical repairs separately.
- Provide [two fictional examples](docs/VALIDATION.md#try-the-fictional-examples) and [verification steps](docs/VALIDATION.md).
