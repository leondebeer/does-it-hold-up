# Private author review

Offer the author a review of the evidence before showing the dashboard with claim counts. This standalone workflow shares the dashboard stylesheet. It works without a plug-in, a survey account or an external service. The software and fictional examples can be reused across projects. Keep identifiable papers, answers, working files, session URLs and images in the authorized private audit directory. No author answer grants permission to publish.

In these commands, replace `PRIVATE` with the path to `My Audit/Internal/ledger`. Quote paths that contain spaces. Keep the questionnaire and its adjacent `responses.json` in the ledger’s `author/` subfolder. From `Internal/ledger/links.json`, the review path is `author/index.html`. From `Internal/P001-handoff.json`, use `ledger/author/index.html`. Both paths lead to the same decisions.

## What the author sees

Number claims C1, C2 and so on when making the plan. Keep these IDs in plan order. State the paper’s argument in plain language, then group closely related issues by topic and primary R. Repeated occurrences of one issue share a single review. Keep independent issues separate. Show the paper’s own words and location before the evidence, the effect on the conclusion and the smallest warranted edit. Include the strongest good-faith reading. If the result holds as written, recommend keeping it.

Use the same four labels for every paper. Base each on the evidence before reading the author’s answer. Explain the consequence for the claim in one sentence.

* **Holds up** means the check supports what the paper says. Show the evidence and offer only **Flag an issue**.
* **Labeling error** means a verified, unambiguous mismatch in a heading, caption, unit, copied count or displayed percentage. For example, 27.9% rounds to 28% even if the text says 27%. Confirm the underlying result and the intended referent. If the calculation reproduces exactly and the interpretation stands, the labeling error costs no points.
* **Minor issue** means a correction or clarification calls for judgment while the conclusion stands. Keep a vote when a label could change which categories readers compare, when the denominator is unresolved or when the fix requires an analysis.
* **Major issue** means that correcting the error materially changes what can be reproduced, how stable a main result is, or what the evidence warrants for a main claim. Identify the claim in the original plan and the affected check. A reversed statement about a secondary outcome can be a minor issue when all three answers for the main claim stand. A supporting calculation counts as major if a main conclusion depends on it. Examples include an unsupported mechanism, an uncertain subgroup difference central to the argument, or a claim that rules out effects still consistent with the data. Identify the affected inference and preserve the parts that hold.

For a labeling error, show the original and corrected value, the evidence and a short explanation. Log it in **Private errata** with “Logged automatically. No response needed.” Offer **Flag an issue**. Only a verified labeling error qualifies for automatic logging. Count neither automatic entries nor checks that hold up as decisions. A flag holds the item out of reader copies for a recheck. An existing objection still keeps the item private if it becomes informational. Silence never means agreement.

Use **Impact** to filter one level. **Sort by → Impact** puts major issues first across claims, then minor issues, labeling errors and checks that hold up. Keep each item under its claim and show every applicable R. Remember each paper’s filters, sorting and current item. Keep these controls independent of progress and grading.

Impact labels have no point values. Never infer impact from willingness to edit. Omit grade hints and scoring. Keep the ledger separate.

### What each decision means

1. **In the paper** gives the claim, a short passage, its location and a link to the original page. Explain why the audit checked it, including reasonable alternative readings. A routine check need not imply a mistake.
2. **What the audit found** reports the evidence. Give the comparison, the relevant numbers and the scope of the check. Keep directives and proposed wording out of the evidence.
3. **Audit assessment** states the auditor’s conclusion about what holds, what differs and whether it affects the claim. For a specific concern, ask “Given the evidence, do you agree with this assessment?” The author evaluates the auditor’s reading after seeing the evidence. Checks that hold up and automatic entries have no vote. Silence implies nothing about the author’s view.
4. **Proposed correction** asks about the actual remedy. Show the shortest wording for a text correction. For a calculation, show what happened before asking whether to include the revised figure, table or analysis in the private replication package. Journal action and sharing each need separate approval.

### Run the correction before asking

Classify each proposal by the work it requires. A wording change, limitation, simple mean or rounded percentage is a text correction. A replacement label or caption is a label correction. Use a table or figure correction when the author needs to inspect revised cells or a redraw. Use reanalysis for a new specification, recode or test. A difficult repair can leave the substantive conclusion intact.

Run the proposed procedure by default under the audit’s data and execution rules. Reuse a verified calculation only when its input, sample, procedure and target match exactly. Identify which results were rerun, redrawn or taken from an earlier check. Compare the original and revised values with units, uncertainty and denominators where relevant. Explain which part of the claim changes and which survives. When the intended rule is unclear, explain the preferred reading and test the credible alternative alongside it.

Show the summary before the assessment controls and make the supporting results available even after a disagreement. A reconstructed result must state its assumptions and limits. When required evidence is unavailable, describe the missing step and withhold the correction vote. Never use a vote on wording as evidence that the author reviewed a new output. Keep the original proposal and answer available. An author’s alternative can have its own comparison without changing the question on record.

Use **Agree**, **Disagree** and **Suggest something else** on every applicable question. A suggestion has one text field. A blank suggestion is a draft. An unanswered question stays open.

| Assessment response | Next step |
|---|---|
| Open or blank suggestion | Show any proposed change for context. Keep its controls inactive. |
| Disagree | Finish the item. Skip the edit and retain the original answer. Disagreement can mean the author considers a detail too small to pursue. Record the choice without inferring a reason. |
| Agree | Ask about the change when one is proposed. If the author declines the correction, keep the agreement in the private record and omit both the finding and correction from reader copies. |
| Written qualification | The edit is optional. Keep the qualification for discussion. An edit cannot be approved while the assessment is qualified. |

The author has the final say on which findings and corrections appear. State this on the questionnaire and in the reader report. A disagreement on either question keeps both parts private, even when the author accepts the finding. Preserve the original response and supporting evidence. The decision controls disclosure. Grades still reflect the full set of main claims. Follow the [review export steps](sharing.md#apply-the-saved-review) for every author-reviewed paper.

Changing or clearing the assessment clears the active edit vote. Preserve earlier rounds and quoted answers separately. If a change to a required question makes previous choices ambiguous, reopen that question for the author. An inactive draft never counts as approval.

Count only items that require a decision in progress, outstanding work and completion totals. An item that holds up stays available alongside the other evidence, even when it is the only item for a claim. A written flag asks the auditor to check something. It has no effect on completion, the finding or the score. Clearing the text removes the flag. When migrating earlier answers, retain past votes as history. Never infer a flag or agreement from them.

## Build and open locally

Read the paper and audit record first. A minimal fictional input is in [test_author_review.py](../scripts/test_author_review.py), function `sample()`. Supply a UTF-8 JSON object with a date and papers keyed by neutral ID. Each paper has a title, short title, journal, year, bare DOI (an empty string if none), ordered claims with statements, quoted sources and issue cards. Each card links to one claim, cites one or more sources and supplies the original context in `intro`, the reason for checking in `why`, the evidence in `finding` and `rows`, and a separate conclusion in `assessment`.

For `impact` use `holds` for Holds up, `label` for Labeling error, `none` for Minor issue or `substantial` for Major issue. Set `label` only after checking the source, intended value and unchanged interpretation. The software checks the format. The reviewers verify the evidence. The builder sets `autoLog` automatically. A labeling error requires an `edit`, `keep` false and a simple text or label correction. A supported check has no edit. For other concerns, supply `edit` with the proposed action or use `keep` true to request an assessment alone.

Review older automatic entries individually. Reassess each `limited` item. Earlier `minor` and `negligible` entries now require a decision. Remove any inherited `autoLog` setting and assign `label` only when verified. The builder and exporter reject an automatic minor or major issue.

The primary R is an integer from 1 to 3. The links object maps each applicable R number to its own explanation. Show all applicable Rs together in navigation, including filtered lists and compact views. Use the primary R for grouping and count each item once.

Every proposal requires a `correction` object with `kind` set to `text`, `label`, `table`, `figure` or `analysis`. Use `target` for the affected exhibit or test. For output changes and supplementary comparisons, give `state` as `verified` or `reconstruction`, a short `summary`, the `method` and a local evidence `trace`. Supply `tables` as a list of objects with `title`, rectangular `rows` including headings, and an optional `note`. A table needs revised cells. A figure needs the card’s `comparison`. A reanalysis needs at least one of these outputs. For work that cannot yet be completed, use `pending` with a reason in `summary` and the evidence location in `trace`. Keep these items out of automatic logging.

Source passages may use an authorized page image in the top-level images object. Use opaque image keys, embedded PNG or JPEG data URLs, positive PDF page numbers and highlight rectangles in percent of page width and height, ordered left, top, width, height. A text-only source retains its quotation and locator.

For a side-by-side figure, include a `comparison` object on the relevant card with a `title`, a `caption` and an `images` list. Supply each image as an embedded PNG data URL in `src` and a description in `alt`. Identify the original and corrected procedures and use common scales. Label reconstructions explicitly. Describe what changed in the figure and what it means for the claim.

For a scored audit, finish the evidence checks and reviewer reconciliation first. Add an `items` object to each paper in `review.json`. Map every question ID to a list of occurrence IDs, such as `"items": {"q1": ["abstract.1", "table1.a"]}`. Use the same mapping under `review.items` in `links.json`. Cover every occurrence. A question about a separate note can use an empty list if the note links to that question. The first command below connects each card to the exact evidence reviewed. A standalone questionnaire without a scoring ledger may use `review.json` directly and skip that command.

Run from the skill directory with Python 3.10 or later. Inspect the assembled evidence, wording, images, permissions and claim coverage before opening the review to the author.

```text
python -B scripts/bind_review.py PRIVATE/review.json PRIVATE/claims.json PRIVATE/bound.json
python -B scripts/author_review.py PRIVATE/bound.json PRIVATE/author/index.html
python -B scripts/review_server.py PRIVATE/author/index.html --session-file PRIVATE/author/session.txt --stable-url --idle-minutes 0 --open
```

In an app with a browser pane, omit `--open` and open the printed local URL in that pane. The server accepts a single review on this computer’s loopback address. Use a trusted computer and a private folder. The local URL grants access to that review. Keep it private. This multi-day invocation disables the idle timeout. Without the explicit option the server defaults to eight idle hours. The launch saves the address and its companion .id file in the private folder. The base link returns to the last viewed paper, item and filters, even when no answer was required. A link with a specific item opens that item. After a restart, relaunch the same command with the drive available. It reuses the same address for this unchanged file when the port is free or already serves the same review. A port conflict can yield a new address. Use one tab for edits. Leave the review tab open until it says **Saved to audit folder**. An older tab cannot overwrite a newer save. If a conflict appears, save a backup and reconcile the versions before restoring. Opening the HTML directly gives browser-only storage. It does not update the answer file.

### Revise the questions

Wait for the saved confirmation, stop the local server and archive the previous ledger under `Internal`. Keep its original answers and evidence intact. Put the revised inputs in the fresh `PRIVATE` ledger. Replace `ARCHIVE` below with the path to the archived ledger.

```text
python -B scripts/bind_review.py PRIVATE/review.json PRIVATE/claims.json PRIVATE/bound.json
python -B scripts/author_review.py PRIVATE/bound.json PRIVATE/author/index.html --previous ARCHIVE/author/index.html
```

Keep paper, claim and item IDs stable. Give a new issue a new ID. Identical items from a version 4 review retain their answers. Changes to a claim, source, evidence, mapping, proposal or result reopen the affected decisions. Inspect the migrated answers and launch the server again. A refusal survives reclassification and later agreement with the assessment alone. To reconsider a declined correction, present it for review again and obtain fresh agreement on both questions. Reconcile older formats manually and keep the original answers private.

## Receive the answers

When the author asks to continue, read the matching local file directly. There is no need to ask them to paste responses. The local service cannot send a chat message or wake the assistant. Respect the same disclosure rules as for every other audit file.

```text
python -B -X utf8 scripts/read_review.py PRIVATE/author/index.html
python -B -X utf8 scripts/read_review.py PRIVATE/author/index.html --paper P001 --details
python -B -X utf8 scripts/read_review.py PRIVATE/author/index.html --errata
```

Replace `P001` with the paper ID from the summary for a different review. The first command reports coverage and agreed edits from `responses.json`. The second includes the author’s active responses for the named paper. The third produces a private JSON list of automatic entries and proposals that leave the substantive conclusion intact, including flags and earlier answers where present. This list includes disagreements and pending entries. For the [final paper](package.md), use the saved review and its revision. The private draft omits major issues and includes unresolved proposals, so it cannot serve as the final list. Do not infer consent, author endorsement or journal action from an entry. In version 4, `items` is the decision denominator and equals `answered` plus `open`. Separate counts show `informational` checks and written `flags`. Filter detailed records on `required` before looking for unfinished decisions. An informational record has both `required` and `complete` set to false. Its optional `flag` contains the author’s text when supplied. Earlier versions keep their original counting rules.

Each reviewed paper export keeps a private snapshot of the answers in `decisions-*.json` beside the questionnaire. Navigation saves leave the previous decision in `responses.previous.json` intact. Archive the questionnaire and its saved answers together before replacing a review. Use the `revision` reported by `read_review.py` for exports. It changes when the author edits an answer, flag or note. The server tracks navigation separately so opening another item or adjusting a filter preserves the decision revision and the existing export. Its save counter protects against simultaneous edits. Raw backups preserve inactive drafts. The prior save remains in `responses.previous.json`. Keep earlier dated rounds unchanged.

An agreed edit requires explicit agreement with both the audit assessment and the change. Count an item once when its applicable questions are answered. Keep coverage separate from result quality. Revisit a judgment only when new evidence or a defensible interpretation warrants it. Verify the relevant check, document what changed, and apply the existing [scoring rules](scoring.md) to each distinct claim once. The dashboard reports the three checks separately. Grades stay in the private ledger.
