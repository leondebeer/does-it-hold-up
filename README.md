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

Read the strongest reasonable interpretation of what the authors actually concluded. Check it against the results, figures, uncertainty, discussion and limitations. Keep proposed future research separate from findings.

```mermaid
flowchart TD
    A{"Enough published evidence to judge the claim?"} -->|No| B["Open"]
    A -->|Yes| C{"What does the evidence support?"}
    C -->|The stated conclusion| D["Supported as written"]
    C -->|A narrower conclusion| E["Supported with qualifications"]
    C -->|Neither| F["Unsupported"]
    classDef green fill:#e1f4eb,stroke:#146a54,color:#114c3e
    classDef blue fill:#e5efff,stroke:#195cb2,color:#164587
    classDef maroon fill:#fae6ee,stroke:#8f2149,color:#721b3b
    classDef grey fill:#eff2f4,stroke:#596571,color:#35424a
    class D green
    class E blue
    class F maroon
    class B grey
```

For example, the fictional reminder trial found no clear improvement in survey response. The authors acknowledged that the interval still allowed a useful benefit. Their conclusion is supported as written. Saying reminders **never work** would go beyond the evidence.

- **Check discrepancies before drawing conclusions.** The sample in a figure may differ from the sample in a table because some respondents skipped a question. Trace the denominators. Flag what remains unclear and explain whether it changes the finding.
- **Use meta-analyses for context.** Compare like populations, outcomes, designs and time periods. Explain differences in effect size and uncertainty. A different pooled estimate alone cannot decide the judgment.
- **Keep the limits visible.** Missing data files carry no penalty. Journal leaves reproduction and new robustness tests open. These counts give no overall grade to a researcher.

[Review rules and fictional example](skills/ai-replication-audit/references/sharing.md#private-journal) · [What changed in this fork](CHANGELOG.md#fork-updates)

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
