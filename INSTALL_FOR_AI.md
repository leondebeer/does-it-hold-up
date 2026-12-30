# Using Does It Hold Up?

Read the [audit algorithm and sources](skills/ai-replication-audit/ALGORITHM.md) in one file. The complete skill is in [skills/ai-replication-audit](skills/ai-replication-audit/SKILL.md). Use that folder intact. It includes the instructions, design catalog, scripts, reference guides and fictional examples.

## If you're starting in a regular chat

Paste the [audit instructions](skills/ai-replication-audit/ALGORITHM.md) into the chat if your assistant can't open the link. Start with the paper and appendix. Ask for the main claims, the evidence for each and a list of checks that would require the original files. You can save that plan and continue in another session.

If the chat can't run the study software, ask for the commands to run yourself. Share only outputs you can provide. Ask the assistant to identify which results it checked and which remain open. For a full audit, the team needs the study software, the ability to run the toolkit scripts and two independent reviews. A single conversation can help you get started.

## If you have the publication only

Follow the [private Journal instructions](skills/ai-replication-audit/references/sharing.md#private-journal). The offline dashboard reads a prepared review. For [statistical checks](skills/ai-replication-audit/references/statistics.md), use base R 4.1 or newer with a UTF-8 locale and `Rscript` on your path. No extra R packages are needed. Run the checks before building the HTML. You can also build the page without R by omitting the statistics file.

## If you want to run the whole toolkit

**From a ZIP or a checkout.** You can use the skill without Git or a GitHub account. Extract the ZIP and open the folder containing this file in an assistant that can work with local files and run code. Ask it to follow the [skill instructions](skills/ai-replication-audit/SKILL.md). Keep study folders and outputs elsewhere.

**Codex.** For a persistent install, copy only the complete `ai-replication-audit` folder to your personal Codex skills directory. Check for an existing skill first and preserve it before any replacement. Start a new session and request `$ai-replication-audit`.

**Claude Code.** The repository root is a local plugin with a single skill in `skills/`. Use a reviewed checkout as the plugin directory. The instructions and scripts stay together. No marketplace service or separate ReproAI installation is required.

Use Python 3.10 or newer, Pillow 10 or newer for images and ReportLab 4 or newer for the errata PDF and demo. These are toolkit dependencies. Run the study itself in its original software. The scorecard uses Segoe UI and Georgia where available. Arial or DejaVu Sans in regular and bold also work. Keep the whole skill folder intact so the scripts can load the bundled assets. Use a separate environment for helper dependencies. Research software depends on the paper. The helper scripts use local files and do not install analysis packages. An ordinary Python environment does not isolate unfamiliar code.

The assistant handles record formats. Authors identify the papers, permissions and destination. They confirm which papers are solo or coauthored, supply missing context and review consequential judgments. No installation step should run research code or upload files.

## Check the installation

In a fresh session, ask the assistant to locate `SKILL.md` and `ALGORITHM.md` in the same skill folder. Ask it to run `python -B scripts/review_demo.py <new-private-folder>` from that folder. Open the generated dashboard. The caption correction should remain after the simulated author withdraws the change to the abstract. The private answers stay under `Internal/`. Use the [validation checklist](docs/VALIDATION.md) for a full test.
