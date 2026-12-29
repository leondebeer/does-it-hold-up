# Does It Hold Up?

**What did the paper find, and how far does the evidence take us?** This fork of [Alexander Kustov’s original project](https://github.com/alexkustov/does-it-hold-up) offers two ways to answer that question.

- **Have the paper?** [Journal](skills/ai-replication-audit/references/sharing.md#private-journal) compares the authors’ conclusions with the published evidence. You can start with a single PDF.
- **Have the data and code too?** The [full self-audit](skills/ai-replication-audit/ALGORITHM.md) also checks whether the analysis reproduces and how the result changes under reasonable alternatives.

Both workflows start in a private folder. The examples here are fictional.

## Journal at a glance

![Fictional passenger surveys. Two claims are supported as written and one needs qualification. One paper has a separate reporting question.](docs/journal.png)

Open an APA 7 reference to see the evidence, the authors’ limitations, what they propose to study next and any additional checks the reviewer suggests. Hover over a label, tap it or focus the overview with the keyboard for a short explanation.

The overview counts **distinct claims**. The orange flag counts **papers** with a detail worth clarifying. A paper in both the first-author and most-cited lists appears once. Filtering leaves the overview totals unchanged. References awaiting full text have their own downloadable list.

## How we judge a claim

Judge each distinct conclusion once. Start with the authors’ strongest defensible reading, then follow the evidence. An orange flag records a question about the paper and can accompany any claim judgment.

<picture>
  <source media="(max-width: 700px)" srcset="docs/claim-review-mobile.svg">
  <img src="docs/claim-review.svg" width="100%" alt="Review the full text, check the authors’ conclusions against the results and limitations, then reconcile two independent reviews. Leave unresolved claims open. Otherwise decide whether the evidence supports the claim as written, supports a narrower claim or cannot justify it.">
</picture>

[Open the full-size diagram](docs/claim-review.svg) · [Read the decision rules as text](skills/ai-replication-audit/references/sharing.md#review-rules)

**How far do the numbers take us?** In the fictional transit survey, reported use rose from 40% to 48%. That description is **supported as written**. Attributing the rise to the route change needs a qualification. The surveys show a change among respondents, but they cannot isolate its cause. If the figure and table show different sample sizes, check for skipped questions before flagging the discrepancy.

**What if the prediction fails?** The fictional reminder trial found no clear improvement in survey response. Its interval still allowed a useful benefit. The authors acknowledged that uncertainty, so their conclusion is supported as written. Saying reminders **never work** would go beyond the evidence.

Missing data files carry no penalty. Journal leaves reproduction and new robustness tests open. These counts give no overall grade to a researcher.

[Try the fictional example](skills/ai-replication-audit/references/sharing.md#build-and-check-the-offline-page) · [What changed in this fork](CHANGELOG.md#fork-updates)

## Try it with a paper

Attach the paper and any available appendix to an assistant authorised to read them. For example, ask the following.

```text
Use the private Journal workflow at https://github.com/leondebeer/does-it-hold-up
to review this paper using the published evidence. Show me the main claims
first. For each one, identify the supporting result, the authors’ strongest
qualification and what remains uncertain. Cite the pages or tables.
```

To build the offline HTML, follow the [Journal instructions](skills/ai-replication-audit/references/sharing.md#private-journal). The renderer displays a prepared review. It does not analyse PDFs.

## Full self-audit

With permission to use the original materials, follow the [full skill](skills/ai-replication-audit/SKILL.md). Two reviewers assess the same evidence independently. A third examines disagreements. The author reviews the findings and decides what to correct and share. Numerical diagnostics stay private.

The full dashboard reports the three checks separately. In this fictional example, the eight-point survey difference reproduces and the authors describe the respondents accurately. A missing interview breakdown leaves one robustness check open.

![Fictional transit survey. The estimate reproduced, robustness is undetermined, and the interpretation is supported.](docs/scorecard.png)

[Full audit algorithm](skills/ai-replication-audit/ALGORITHM.md) · [Setup instructions](INSTALL_FOR_AI.md) · [Method credits](NOTICE.md)
