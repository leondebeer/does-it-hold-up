# Validation

These checks use only fictional inputs. They test the tools and the reporting workflow. They cannot establish that a real study has been fully checked or estimate a detection rate.

## Try the fictional examples

Use Python 3.10 or newer in a separate environment with Arial or DejaVu Sans available. Start in the directory containing the `does-it-hold-up` folder. Choose unused output names. The first command installs Pillow and ReportLab.

```sh
python -m pip install -r does-it-hold-up/requirements.txt
python -B -m unittest discover -s does-it-hold-up/skills/ai-replication-audit/scripts -p "test_*.py"
python -B does-it-hold-up/skills/ai-replication-audit/scripts/trace_demo.py
python -B does-it-hold-up/skills/ai-replication-audit/scripts/demo.py audit-demo
python -B does-it-hold-up/skills/ai-replication-audit/scripts/review_demo.py review-demo
```

Open `audit-demo/index.html` to explore the scorecard and the corrected caption. Open `review-demo/index.html` to see how the questionnaire handles a change of mind. Compare the final errata with the earlier copy under `review-demo/Internal/previous`. The caption correction stays and the declined edit disappears.

- The numerical example checks one claim in three locations. The two fresh package runs each report 8.0 percentage points. The earlier appendix caption says 7.0. Equal weighting of the two areas yields 8.17 points. Both area differences remain positive. The report groups this into one correction, and the claim counts once. In both demos, the caption correction stays in the errata and reproducibility earns 100 (A). The calculation matches exactly and the interpretation stands.
- The independent input checks should flag four faulty rules even though they regenerate the same stored outputs. A correct comparison should stay clean.
- The tests exercise changed plans and catalogs, missing evidence, missed time periods, survey coding, contrast uncertainty, repair limits, file and output integrity, score arithmetic, and the private dashboard.

In `audit-demo/Internal/ledger/`, check `errata.json` for one correction, `record.json` for three occurrences, and the paper record for the same coverage. Run `python -B does-it-hold-up/skills/ai-replication-audit/scripts/score_points.py audit-demo/Internal/ledger/claims.json` to compare the example with its plan. The tests cover a missing or demoted main claim, a changed display score, open evidence, an incorrect paper, a repeated correction and a report outside the private folder.

Check that the overview shows three clear checks in the simple demo. In the saved review example it should show two clear checks and one without a verdict. Choose **View scorecard**, then open the fictional paper from its title and the result from **Open claim and evidence**. For a collection, open a result using its claim number. Check that the caption correction remains visible. The simple demo shows Reproduced, Robust and Supported. The saved review example shows Undetermined for robustness because interview-mode counts are missing. Compare the PNG and its embedded description with the dashboard. Check both spacing settings on desktop and mobile. The printed scorecard fits one US Letter page, without controls. Verify the [three questions](../skills/ai-replication-audit/references/sharing.md#scorecard-content), the GitHub title link and the optional ORCID link. Check equal title sizes and publication years with any bibliography suffixes. Test the footer with and without a materials URL. Check that the builder rejects a URL with a query instead of silently changing the link. Check the default Does It Hold Up? Venn diagram and Popular by Design logo in both formats. Check the separate paper folders for matching Markdown and PDF errata, contextual explanations and native scripts.

In `audit-demo/`, compare the README and script in `Papers/P001/Replication/` with the tested copy in `Internal/P001/package/`. Check the result and manifest in `Internal/P001/`. Verify that `replication.kind` in `Internal/P001-handoff.json` and `package_kind` in the paper entry in `Internal/ledger/links.json` both say `original`. Follow the package links from the report and dashboard. A first package assembled from private scripts keeps this label even after an edit. In a separate fictional case that revises an earlier public package, use `updated` in both places and verify that the links open `Updated replication/`.

Test two fictional decisions. Decline one finding. Accept another finding and decline its correction. Verify that both items and their proposed corrections remain in the private record and disappear from every shared output, including linked reports, embedded data and downloads. Check that the author’s final say is explicit, the adjudications and grades are unchanged and each main claim still counts. Keep raw location counts in the private ledger. For a missing analysis, verify that the report explains what readers cannot establish.

For a mixed collection of fictional papers, verify that the HTML source, image and alt text include only aggregate information about coauthored work. Compare the headline and three sets of counts against the active scope. Limiting the list to five titles must preserve all denominators. Verify that changing only private robustness points between 70 and 80 leaves the public output unchanged. Test a sensitive result with supported interpretation, missing evidence and different reviewer labels at the same points. Check that a changed assessment or dropped occurrence cannot silently pass.

## For maintainers

For the publication-only Journal, run `Rscript --vanilla test_stat_checks.R` from `skills/ai-replication-audit/scripts` with base R 4.1 or newer in a UTF-8 locale. Run the [fictional Journal example](../skills/ai-replication-audit/references/sharing.md#build-and-check-the-offline-page) in separate fresh folders with and without the optional checks. Both pages should have identical claim ratings and one flagged paper. Selecting the three verified checks should show two papers. Selecting the one reporting question should show only the route survey. Open it to check the source, inputs and interpretation.

After discovering a recurring failure, state the mechanism and the affected designs. Add the smallest example that exposes it and a clean comparison that must stay clean. Update the design catalog, test it and record the scope in the change log. Keep earlier software and evidence available to their owners. Reopen only the affected checks and explain any changed judgment.

In `review-demo/` verify that a change of opinion removes the abstract edit but preserves the caption correction. The planned comparison by interview mode should remain Open. Changing only the last question viewed should preserve the export. Changing a returned result, an item mapping or an approved file must stop the export until the affected work has been reviewed again. Try a manually inspected package with an approved attachment, then edit the attachment and check that the dashboard refuses it.

Copy only `index.html`, `scorecard.png`, `Audit/` and `Papers/` into a fresh folder. Follow the links without the private files. Check the audit date and method version on the evidence page. Verify that the errata PDF repeats column headings on continuation pages.

Before release, verify all bundled files in a clean directory, confirm credits and redistribution rights, check version agreement, run the tests and inspect every artifact for private content. Never include an author's working files in a distribution.

## Optional illustration of scope

A study can tell us how much a change in refugee admissions affected county crime rates while telling us very little about how often refugees offend relative to other residents. Both readings can start from the same coefficient and standard error. [Riaz, Appendix D](https://static.cambridge.org/content/id/urn%3Acambridge.org%3Aid%3Aarticle%3AS0007123426101525/resource/name/S0007123426101525sup001.pdf#page=23) shows how a large difference between groups can have little effect on the county rate when arrivals make up a small share of residents.
