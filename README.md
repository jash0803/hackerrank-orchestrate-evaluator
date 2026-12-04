# HackerRank Orchestrate Evaluator

<table>
  <tr>
    <td align="center" width="96"><img src="https://cdn.simpleicons.org/claude/D97757" alt="Claude Code" width="28" height="28"><br><sub><b>Claude Code</b></sub></td>
    <td align="center" width="96"><img src="https://www.google.com/s2/favicons?domain=openai.com&amp;sz=64" alt="Codex" width="28" height="28"><br><sub><b>Codex</b></sub></td>
    <td align="center" width="96"><img src="https://www.google.com/s2/favicons?domain=antigravity.google&amp;sz=64" alt="Antigravity" width="28" height="28"><br><sub><b>Antigravity</b></sub></td>
    <td align="center" width="96"><img src="https://www.google.com/s2/favicons?domain=grok.com&amp;sz=64" alt="Grok Build" width="28" height="28"><br><sub><b>Grok Build</b></sub></td>
    <td align="center" width="96"><img src="https://cdn.simpleicons.org/githubcopilot/000000/ffffff" alt="GitHub Copilot" width="28" height="28"><br><sub><b>GitHub Copilot</b></sub></td>
    <td align="center" width="96"><img src="https://cdn.simpleicons.org/opencode/000000/ffffff" alt="OpenCode" width="28" height="28"><br><sub><b>OpenCode</b></sub></td>
  </tr>
</table>

A plugin for Claude Code, Codex, Antigravity, Grok Build, GitHub Copilot and OpenCode that **self-evaluates a HackerRank Orchestrate hackathon submission** with the same
four-signal rubric the organizers use, for any edition (May, June, August, September, October 2026, and new months
as they are published).

> **Note:** This is an independent hobby project and is not affiliated with, endorsed by, or connected to HackerRank. I built it for my own use and am sharing it in case others find it helpful — especially for practicing on previous HackerRank Orchestrate editions and seeing how a submission might score.

```
Final = 0.10 × Chat Transcript + 0.30 × Interview + 0.30 × Output CSV + 0.30 × Code Zip
```

| Signal | How this plugin scores it |
|---|---|
| **Code Zip** (30%) | Judge reads your full code + README against the month's problem statement. Agent architecture 30 · Prompt & tool craft 30 · Robustness 25 · Engineering rigor 15. Only behavior observable in source counts; README claims without code are flagged. |
| **Output CSV** (30%) | No golden dataset needed: deterministic contract checks (columns, row coverage, allowed values, month rules such as payment-plan math or `steps_json` ordering), then an **LLM-as-judge re-derives every row** from the problem statement + dataset context and scores it 0–100, plus one submission-level safety score. Generic/empty/contradictory justifications are capped at 70. |
| **Chat Transcript** (10%) | Your contest `log.txt` — scored on how *you* directed the AI: architecture ownership 35 · technical specificity 25 · iteration & verification 25 · safety awareness 15. |
| **AI Judge Interview** (30%) | Replaces the 30-min voice interview with an **interactive Q&A in your terminal**: 8–10 questions, one at a time, grounded in your actual code and worst CSV rows; your claims are checked against the code. Technical depth 40 · Judgment 25 · Communication 20 · Honesty 15. |

Each month's problem statement, dataset and sample labels are **fetched at runtime** from the public
`interviewstreet/hackerrank-orchestrate-<month>26` repo (sparse clone, cached in `~/.cache/orchestrate-eval/`), so you don't need to clone
anything.

## Install

### Claude Code
```
/plugin marketplace add jash0803/hackerrank-orchestrate-evaluator
/plugin install hackerrank-orchestrate@hackerrank-orchestrate-evaluator
```

### Codex
```
codex plugin marketplace add jash0803/hackerrank-orchestrate-evaluator
codex plugin add hackerrank-orchestrate@hackerrank-orchestrate-evaluator
```
(or install **HackerRank Orchestrate** from `/plugins` inside `codex`). Start a new session afterwards.

### Antigravity
```
agy plugin install https://github.com/jash0803/hackerrank-orchestrate-evaluator
```
(or `/plugin install https://github.com/jash0803/hackerrank-orchestrate-evaluator` inside the Antigravity CLI/app).

### Grok Build
**Terminal (`grok`)** — Grok reads Claude Code marketplaces and plugins, so the same marketplace works:
```
grok plugin marketplace add jash0803/hackerrank-orchestrate-evaluator
grok plugin install hackerrank-orchestrate@hackerrank-orchestrate-evaluator
```
(or browse the **Marketplace** tab under `/plugins`).

**Agents Window (desktop app)** — open **Customize → Install → From GitHub Repository** and enter
`https://github.com/jash0803/hackerrank-orchestrate-evaluator` (the repo ships `.cursor-plugin/marketplace.json`, the manifest format Grok Build uses).

Both surfaces also read `~/.agents/skills`, so the skills installer below works too (`--grok` for `~/.grok/skills`).

### GitHub Copilot (CLI and VS Code)
```
copilot plugin install jash0803/hackerrank-orchestrate-evaluator
```
or via the marketplace: `copilot plugin marketplace add jash0803/hackerrank-orchestrate-evaluator` then
`copilot plugin install hackerrank-orchestrate@hackerrank-orchestrate-evaluator`.
In VS Code: Command Palette → **Chat: Install Plugin from Source** → `https://github.com/jash0803/hackerrank-orchestrate-evaluator`
(VS Code also picks up plugins installed by Copilot CLI).

### OpenCode
OpenCode plugins are JS/TS code modules and cannot carry skills, so install the skills directly:
```
curl -fsSL https://raw.githubusercontent.com/jash0803/hackerrank-orchestrate-evaluator/main/install/install-skills.sh | bash -s -- --opencode
```
(OpenCode also reads `~/.agents/skills` and `~/.claude/skills`, so the default install works too.)

### Any agent that supports Agent Skills (fallback)
```
curl -fsSL https://raw.githubusercontent.com/jash0803/hackerrank-orchestrate-evaluator/main/install/install-skills.sh | bash
```
By default copies the skills into `~/.agents/skills` (read by Codex, Grok Build, GitHub Copilot and OpenCode),
`~/.claude/skills` (Claude Code) and, if present, `~/.gemini/config/skills` (Antigravity).
Pick targets with `--codex`, `--claude`, `--antigravity`, `--grok`, `--copilot`, `--opencode` or `--dest DIR`.

## Use

When your solution is finished, open a **new session** in your Orchestrate project folder and run the command with the
month, as your **first message**:

| Agent | Command |
|---|---|
| Claude Code | `/hackerrank-orchestrate:orchestrate-evaluate may` |
| Codex | `$orchestrate-evaluate may` |
| Antigravity, Grok Build, GitHub Copilot | `/orchestrate-evaluate may` |
| OpenCode | `@orchestrate-evaluate may`, or ask: "evaluate my HackerRank Orchestrate May submission" |

The evaluator ignores the `AGENTS.md` in your project, so there is no onboarding and no logging. Anything you type before
the command can still start them.

The evaluator will:
1. **Find** your code (or `code.zip`), `output.csv` and `log.txt`. It asks only if something is missing or unclear.
2. **Fetch** that month's problem statement and dataset.
3. **Judge** code, CSV (every row) and transcript, in parallel subagents where the harness supports them.
4. **Interview** you, one question at a time (type `skip` or `stop` any time; skipped questions score 0).
5. Write `orchestrate_eval_report.md` and `orchestrate_eval_scores.json` in your project folder.

Run one signal on its own:

| Skill | What it does |
|---|---|
| `orchestrate-judge-code` | Code Zip score + code map |
| `orchestrate-judge-csv` | Output CSV score (contract checks + LLM-as-judge + safety) |
| `orchestrate-judge-transcript` | Chat Transcript score |
| `orchestrate-interview` | Mock AI-judge interview |

Arguments are passed through, e.g. `/hackerrank-orchestrate:orchestrate-evaluate october skip interview`.

> Keep `.orchestrate-eval/`, `orchestrate_eval_report.md` and `orchestrate_eval_scores.json` **out of your submitted code.zip**.

## Cost and time
Every output row is judged. Rough scale: May 29 rows, June 44, August 110, September 250, October 518. September and
October take a while and consume a meaningful number of tokens. Run with your strongest model for the most consistent
judging. Media (June images, August image/voice notes, September images) is downloaded once and cached.

## Honest limitations
- Scores are **estimates**. The official Output CSV grader uses hidden golden labels; here an LLM re-derives the answers.
- The interview is text, not voice, and is run by the same model that judged your code.
- LLM judging has variance. Rubrics use anchored score bands and all arithmetic is done in `score.py` to keep it as
  repeatable as possible.

## Adding a new month
Add an entry to `skills/orchestrate-evaluate/references/months.json` (repo URL, input/output files,
key column, output columns, allowed values, month-specific rules, required deliverables, transcript location).
Unregistered months still work in **generic mode**: the repo URL is derived from the month name and the output schema
is read from the fetched `output.csv` template.

## Layout
The repository root **is** the plugin (one `skills/` folder, one manifest per tool):
```
.claude-plugin/plugin.json + marketplace.json   Claude Code plugin + marketplace
.codex-plugin/plugin.json                       Codex plugin manifest
.agents/plugins/marketplace.json                Codex marketplace
.antigravity-plugin/plugin.json                 Antigravity plugin manifest
.cursor-plugin/plugin.json + marketplace.json   Grok Build (Agents Window) plugin + marketplace
                                                (Grok CLI and GitHub Copilot read the .claude-plugin manifests)
skills/
  orchestrate-evaluate/                         entry point + shared scripts and rubrics
    scripts/    detect · fetch_month · validate_csv · pack_rows · extract_transcript · score   (Python 3 stdlib only)
    references/ months.json · rubric_{code,csv,transcript,interview}.md · result_schemas.md
  orchestrate-judge-code/  orchestrate-judge-csv/  orchestrate-judge-transcript/  orchestrate-interview/
install/install-skills.sh                       plain-skills installer
```

## Development
```
python3 -m unittest discover tests            # tests/ is local-only (gitignored, not shipped)
claude plugin validate .
agy plugin validate . --strict
claude --plugin-dir .                         # try it locally inside an Orchestrate project
```

## Disclaimer
This is a personal hobby project, not an official HackerRank tool, and it is not affiliated with or endorsed by HackerRank. Scores are unofficial estimates. The rubric descriptions are based on HackerRank's published Orchestrate evaluation write-up.
