# Does It Hold Up?

This fork adapts [Alexander Kustov’s original project](https://github.com/alexkustov/does-it-hold-up). It keeps numerical judgments private and reports the evidence for each claim under three separate checks.

We all make mistakes. How often, though, do we go back and check whether any of them made it into our published work before someone brings it up? I put together this tool to make it easier for you to do a *good-faith* audit of your own research with the help of AI.

For instance, you can attach a PDF of one of your papers and the appendix to a regular chat and ask the following:

```text
Can you do a good-faith AI audit of this paper for me, following
the audit algorithm here? https://github.com/leondebeer/does-it-hold-up

Let's go over the main claims of the paper together first.
```

Or you can just copy and paste [the audit algorithm](skills/ai-replication-audit/ALGORITHM.md). For the full audit you'll need the data and the code you used in the paper. If you use Codex or Claude Code, ask it to follow the [full skill](skills/ai-replication-audit/SKILL.md) and point it to the folder with your paper and replication files.

I would actually take a couple of minutes to go through the list of claims your AI comes up with. In my case there was quite a bit of back and forth about what exactly it is that I'm claiming in a particular paper. Did I really say that X doesn't affect Y? I thought all I said was that I didn't find any evidence that it did. Well, it turns out you can easily say one thing in the results section and the other in the abstract.

Apart from the usual checking of whether your results are reproducible and robust, I wanted to make sure that you also get to revisit some of these possibly unwarranted extrapolations (what I call "rigor of inference" below). Where a proposed correction involves redoing the analysis, I also have the AI go ahead and do it whenever possible.

So you get to see all of this, side by side, in a private questionnaire after two AI reviewers have gone over your paper independently (with a third one adjudicating disagreements). You can agree, disagree or suggest something else. Importantly, you get the last word on what to correct and what to share.

The fictional example below shows why the checks are separate. The eight-point survey difference reproduces. A caption needs correction. The authors accurately describe the respondents, but the missing interview breakdown leaves one planned robustness check open. The reviewer can acknowledge all three facts without assigning the paper a single grade.

For a paper-only review, [Journal](skills/ai-replication-audit/references/sharing.md#private-journal) displays the publication list, claim summaries and details worth clarifying. It leaves reproduction and robustness open. The repository includes a fictional example. Keep the papers and the resulting dashboard private.

![Fictional transit survey. The estimate reproduced, robustness is undetermined, and the interpretation is supported.](docs/scorecard.png)

[Full audit algorithm](skills/ai-replication-audit/ALGORITHM.md) · [Setup instructions](INSTALL_FOR_AI.md) · [Method credits](NOTICE.md)
