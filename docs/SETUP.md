# Set up a private audit

You can leave your research files where they are. To start with an empty workspace, open the folder containing `does-it-hold-up` and run this command with Python 3.10 or later. If you named your copy differently, substitute that folder name.

```sh
python -B does-it-hold-up/skills/ai-replication-audit/scripts/init_audit.py
```

Open `My Audit/Start here.md`. The command creates folders and Markdown templates offline. It never copies research files, runs study code or replaces existing files.

To choose a different location, add `--parent "path to an existing private folder"` outside the toolkit. Add `--papers 3` to prepare `P001` through `P003`. You can rerun the command with a larger total as you add papers.

For an optional trial with invented data, see the [two examples](VALIDATION.md#try-the-fictional-examples).

## Start with one paper

Leave the paper, appendix and replication files where they are, or put permitted copies in `My Audit/Internal/P001/`. Before opening a folder in an assistant, check that the agreement allows AI access and indexing. Otherwise keep restricted data in the approved environment outside the assistant’s reach. Have an authorized researcher run the code there and check the outputs before sharing any permitted summaries.

> Use Does It Hold Up? for P001. Start with an inventory and a plan. Keep the originals intact. Save working records in My Audit/Internal, evidence in My Audit/Audit/P001 and the finished materials in My Audit/Papers/P001.

## One set of files for the assistant

Use the [saved review example](../skills/ai-replication-audit/scripts/review_demo.py) to see how the inputs fit together. The assistant prepares these records. The author answers the questionnaire.

- Keep each paper’s plan, checks, design plan, design results and independent reviews together under `Internal/ledger/P001/` for P001. For one paper the example uses the ledger folder itself.
- After independent review, [match each question to its evidence](../skills/ai-replication-audit/references/author-review.md) with `bind_review.py`. Use the same item map in `links.json`.
- Use `Internal/ledger/author/index.html` and the adjacent `responses.json` across the collection. Keep one copy of the current answers.
- In `Internal/P001-handoff.json`, point to `ledger/author/index.html` and use `replication.source` to identify the private script folder, such as `P001`.
- In `Internal/ledger/links.json`, point to `author/index.html`. Keep `card.json` and `claims.json` next to the link map. Both paths to the questionnaire lead to the same file.
- Check the proposed handoff and use the [paper exporter](../skills/ai-replication-audit/references/package.md) with `--freeze` to record the exact text and files before exporting.
- When an answer changes, archive the old output privately and rebuild from one decision revision. Navigation alone leaves that revision unchanged. Keep the export receipts, saved answers and other files under Internal private.

## After review

You have the final say on what to include and whether to share it. If this is the first replication package for the paper, the assistant prepares it from your original analysis files. The finished folder looks like this.

```text
Papers/P001/
  Errata.md
  Errata.pdf
  Replication/
    README.md
    [permitted original scripts and marked updates]
```

If you previously made a replication package public, the folder is called `Updated replication/`. Its README links to that release and explains what changed. For either type of package, the README lists the versions used, where readers can obtain them and which checks depend on unavailable files.

The [paper exporter](../skills/ai-replication-audit/references/package.md) uses the final decisions and the same text for both documents. The errata state which findings hold, define the three checks and identify which apply to each issue. Major issues come first, followed by minor and labeling issues. The scorecard fits one page. The errata can run longer.

Keep the [scoring ledger](../skills/ai-replication-audit/references/scoring.md#worked-example) in `Internal/ledger/claims.json` beside `links.json`. Store evidence pages and optional [DOI lookup records](CITATION_GUIDE.md) under `Audit/P001/`. The starter leaves existing files untouched. For an earlier audit, keep the prior version and use a new folder for the revised export.
