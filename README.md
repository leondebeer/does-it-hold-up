# Does It Hold Up?

**What did the paper find, and how far does the evidence take us?** This fork of [Alexander Kustov’s original project](https://github.com/alexkustov/does-it-hold-up) offers two ways to answer that question.

- **Have the paper?** [Journal](skills/ai-replication-audit/references/sharing.md#private-journal) compares the authors’ conclusions with the published evidence. You can start with a single PDF.
- **Have the data and code too?** The [full self-audit](skills/ai-replication-audit/ALGORITHM.md) also checks whether the analysis reproduces and how the result changes under reasonable alternatives.

Both workflows start in a private folder. The examples here are fictional.

## Journal at a glance

![Fictional passenger surveys. Two claims are supported as written and one needs qualification. Five statistical checks include one question about sample size.](docs/journal.png)

Open an APA 7 reference to see the evidence, the authors’ limitations, what they propose to study next and any additional checks the reviewer suggests. Hover over a label, tap it or focus the overview with the keyboard for a short explanation.

The overview counts **distinct claims**. The orange flag counts **papers** with a detail worth clarifying. The statistical row counts **individual checks**. Select a count to see the relevant papers, then open a reference for the calculation, source and interpretation. Several questions can concern one paper. None automatically lowers claim support.

A paper in both the first-author and most-cited lists appears once. Filtering leaves the overview totals unchanged. References awaiting full text have their own downloadable list.

## What do the statistical checks cover?

The reviewer selects important results and records the printed inputs. An optional R script checks the arithmetic, including percentages, test probabilities, intervals and correlations. It also allows for rounding. The reviewer checks the methods and explains what any difference means.

- **Different sample sizes.** A table may include everyone who responded, while a model uses only complete cases. Look for an explicit note about exclusions, weighting or how the software handled missing answers. If the reason is unknown, leave the question open.
- **Different p values.** Suppose a table gives *p* = .032 and the text says *p* < .001. Both meet a .05 cutoff. Only the text implies significance at .01. Report the discrepancy and its consequence under the study’s own rule.
- **Different correlations.** An observed correlation, a correction for measurement error and a latent factor correlation can all differ. Read the table notes before comparing the two halves of a matrix.

Checks are selective. Their counts depend on which questions were examined and cannot rank researchers. [See the five outcomes, calculation rules and worked example](skills/ai-replication-audit/references/statistics.md).

## How we judge a claim

Judge each distinct conclusion once. Start with the authors’ strongest defensible reading, then follow the evidence. An orange flag records a question about the paper and can accompany any claim judgment.

<picture>
  <source media="(max-width: 700px)" srcset="docs/claim-review-mobile.svg">
  <img src="docs/claim-review.svg" width="100%" alt="Read the claim in context. Match samples and models, check the statistics and record their outcomes separately. Consider relevant syntheses and reconcile independent reviews. Leave unresolved claims open. Otherwise decide whether the evidence supports the claim as written, supports a narrower claim or cannot justify it.">
</picture>

[Desktop diagram](docs/claim-review.svg) · [Mobile diagram](docs/claim-review-mobile.svg) · [Decision rules as text](skills/ai-replication-audit/references/sharing.md#review-rules)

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
qualification and what remains uncertain. Check the key numbers against
the tables and explain whether any discrepancy changes the conclusion.
Cite the pages or tables.
```

To build the offline HTML, follow the [Journal instructions](skills/ai-replication-audit/references/sharing.md#private-journal). The renderer displays a prepared review. It does not analyse PDFs.

## Full self-audit

With permission to use the original materials, follow the [full skill](skills/ai-replication-audit/SKILL.md). Two reviewers assess the same evidence independently. A third examines disagreements. The author reviews the findings and decides what to correct and share. Numerical diagnostics stay private.

The full dashboard reports the three checks separately. In this fictional example, the eight-point survey difference reproduces and the authors describe the respondents accurately. A missing interview breakdown leaves one robustness check open.

![Fictional transit survey. The estimate reproduced, robustness is undetermined, and the interpretation is supported.](docs/scorecard.png)

[Full audit algorithm](skills/ai-replication-audit/ALGORITHM.md) · [Setup instructions](INSTALL_FOR_AI.md) · [Method credits](NOTICE.md)
