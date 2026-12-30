# Statistical checks in the private Journal

Select results that matter to the central claims, including relevant sample counts. Record what you checked and any limits. These checks assess internal consistency of the available evidence. They cannot establish reproduction, study quality or a researcher’s accuracy rate.

## Match the evidence first

- Follow the flow from recruitment to each analysis. Check subgroup eligibility, attrition, skipped items, weighting, imputation, pairwise or listwise deletion, model-specific exclusions and software settings. A footnote can explain a different denominator. A plausible explanation without documentation remains a possibility. Never presume intent.
- Identify the exact test, tails, degrees of freedom, uncertainty method, scale and comparison. Check what stars mean. They may indicate effect size. Record both a reporting difference and its consequence under the paper’s decision rule, including any multiplicity adjustment. For instance, .032 and < .001 both clear .05, but only the latter clears .01. A typo is possible. Neither number alone establishes practical importance.
- Read the headings, both triangles and diagonal of each correlation table. Separate observed Pearson, rank, corrected and model-estimated correlations. Check each group and model separately. Do not use a simple Pearson test for latent variables, complex designs, adjusted results or uncertain pairwise counts. A feasible matrix only establishes that its entries can coexist. Pairwise missingness can produce an indefinite matrix.
- Distinguish normal, bootstrap, robust and posterior intervals. Match standardisation before multiplying paths. Use ordinary ML fit formulas only if the estimator and fit definitions agree. When details are missing, describe the missing information and leave the calculation open.

## Record and run

In a fresh [Journal folder](sharing.md#private-journal), transcribe selected results to `Internal/statistics.psv` in UTF-8. Use one line per question and the exact header below. The example is fictional.

```text
paper|page|source|method|values|reported|note
P001|4|Table 2 and results|p_compare|.032|<.001|The table and text agree at .05 but differ at .01.
P001|5|Table 3|explained|-|-|The note explicitly limits the analysis to complete responses.
```

Use physical PDF pages, decimal points, spaces between inputs, ASCII inequalities and all printed trailing zeros. Give percentages as numbers on the 0–100 scale. Optionally append an `alpha` column for a comparison cutoff on each line. The default .05 is illustrative when the paper gives no rule. Use a numeric target printed in the source, never one calculated for the check itself.

| Method | Inputs in order | Reported value |
|---|---|---|
| `t`, `z`, `wald` | t and df, z alone, or estimate and SE | Two-sided p or bound |
| `f`, `chisq` | F and both df, or χ² and df | Upper-tail p or bound |
| `pearson`, `pearson_greater`, `pearson_less` | Observed r and pairwise N | Two-sided, upper- or lower-tail p or bound |
| `p_compare` | First printed numeric p | Second p or bound for the same test |
| `sum`, `percent` | Component counts, or count and denominator | Total or percentage |
| `delta`, `product`, `attenuation` | New and old, two paths, or original and adjusted | Difference, product or percentage decrease |
| `shared`, `disattenuate` | r alone, or observed r and two reliabilities | Shared variance in percent or corrected r |
| `alpha` | Item count and mean inter-item r | Standardised alpha |
| `odds`, `orci`, `waldci` | Logit coefficient alone, logit coefficient and SE, or estimate and SE | Odds ratio or both endpoints of a normal 95% interval on the appropriate scale |
| `rmsea_ml`, `cfi_ml` | χ², df and N, or model χ², df and baseline χ², df | Conventional unscaled ML index |
| `matrix_observed`, `matrix_latent`, `matrix_cfa`, `matrix_esem` | Lower triangle by row, at least three variables, diagonal omitted | `-` |

Counts and integer df are exact. Other inputs allow half a unit in the last printed decimal. For fractional df or unsupported methods, record a contextual check. Matrix inputs use unit diagonals. If the source uses an upper triangle, transpose it first. Specify any subset and variable order.

From the skill directory, use base R 4.1 or newer in a UTF-8 locale. Replace `review` with your private folder.

```sh
Rscript --vanilla scripts/stat_checks.R review/Internal/statistics.psv review/Internal/statistics.tsv
```

Check the output against the article before building the Journal. The renderer reads the TSV when present. It also accepts older portfolios without checks. [Try the complete passenger survey example](sharing.md#build-and-check-the-offline-page).

## Interpret the result

**Verified** means the selected arithmetic agrees at printed precision or the matrix is feasible. **Explained** includes compatibility after rounding or a documented difference. **Worth clarifying** identifies a remaining question. **Uncheckable** covers missing inputs or a bound that rounding could cross. Reserve **Inconsistent** for a contradiction confirmed by independent review after matching the analysis, checking plausible explanations and recording the evidence. The calculator never assigns it automatically.

For a contextual judgment, use `explained`, `clarify`, `unavailable` or `inconsistent`, enter `-` in both numeric fields and give the evidence and consequence in the note. Replace a provisional question when resolved. The dashboard counts checks separately from papers and combines open reporting flags by paper. Revisit a claim only if the evidence changes its meaning. Never deduct points mechanically.
