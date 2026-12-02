# HackerRank Orchestrate Evaluator

<p>
  <img src="https://cdn.simpleicons.org/claude" alt="" height="18" align="center"> <b>Claude Code</b>&nbsp;&nbsp;·&nbsp;&nbsp;
  <img src="https://www.google.com/s2/favicons?domain=openai.com&sz=64" alt="" height="18" align="center"> <b>Codex</b>&nbsp;&nbsp;·&nbsp;&nbsp;
  <img src="https://www.google.com/s2/favicons?domain=antigravity.google&sz=64" alt="" height="18" align="center"> <b>Antigravity</b>&nbsp;&nbsp;·&nbsp;&nbsp;
  any agent that supports Agent Skills
</p>

A Claude Code / Codex / Antigravity plugin that **self-evaluates a HackerRank Orchestrate hackathon submission** with the same
four-signal rubric the organizers use, for any edition (May, June, August, September, October 2026, and new months
as they are published).

```
Final = 0.10 × Chat Transcript + 0.30 × Interview + 0.30 × Output CSV + 0.30 × Code Zip
```

| Signal | How this plugin scores it |
|---|---|
| **Code Zip** (30%) | Judge reads your full code + README against the month's problem statement. Agent architecture 30 · Prompt & tool craft 30 · Robustness 25 · Engineering rigor 15. Only behavior observable in source counts; README claims without code are flagged. |
| **Output CSV** (30%) | No golden dataset needed: deterministic contract checks (columns, row coverage, allowed values, month rules such as payment-plan math or `steps_json` ordering), then an **LLM-as-judge re-derives every row** from the problem statement + dataset context and scores it 0–100, plus one submission-level safety score. Generic/empty/contradictory justifications are capped at 70. |
| **Chat Transcript** (10%) | Your `log.txt`, Claude Code sessions, Codex rollouts or `agent-trace.zip` — scored on how *you* directed the AI: architecture ownership 35 · technical specificity 25 · iteration & verification 25 · safety awareness 15. |
| **AI Judge Interview** (30%) | Replaces the 30-min voice interview with an **interactive Q&A in your terminal**: 8–10 questions, one at a time, grounded in your actual code and worst CSV rows; your claims are checked against the code. Technical depth 40 · Judgment 25 · Communication 20 · Honesty 15. |

Each month's problem statement, dataset and sample labels are **fetched at runtime** from the public
`interviewstreet/hackerrank-orchestrate-<month>26` repo (sparse clone, cached in `~/.cache/orchestrate-eval/`), so you don't need to clone
anything.

## Install

### Claude Code
```
/plugin marketplace add jash0803/hackerrank-orchestrate-evaluation
/plugin install hackerrank-orchestrate@hackerrank-orchestrate-evaluation
```

### Codex
```
codex plugin marketplace add jash0803/hackerrank-orchestrate-evaluation
codex plugin add hackerrank-orchestrate@hackerrank-orchestrate-evaluation
```
(or install **HackerRank Orchestrate** from `/plugins` inside `codex`). Start a new session afterwards.

### Antigravity
```
agy plugin install https://github.com/jash0803/hackerrank-orchestrate-evaluation
```
(or `/plugin install https://github.com/jash0803/hackerrank-orchestrate-evaluation` inside the Antigravity CLI/app).

### Any agent that supports Agent Skills (fallback)
```
curl -fsSL https://raw.githubusercontent.com/jash0803/hackerrank-orchestrate-evaluation/main/install/install-skills.sh | bash
```
Copies the skills into `~/.agents/skills` (Codex), `~/.claude/skills` (Claude Code) and, if present,
`~/.gemini/config/skills` (Antigravity). Use `--codex`, `--claude` or `--antigravity` to pick.

## Use

Open your agent **in your Orchestrate project folder** and run:

| Claude Code | Codex | Antigravity |
|---|---|---|
| `/hackerrank-orchestrate:orchestrate-evaluate` | `$orchestrate-evaluate` or "evaluate my HackerRank Orchestrate submission" | `/orchestrate-evaluate` |

The evaluator will:
1. **Detect** the month (git remote, AGENTS.md, problem statement, output header), your code (or `code.zip`), `output.csv`
   and transcript, then ask you to confirm or fill gaps.
2. **Fetch** that month's problem statement and dataset.
3. **Judge** code, CSV (every row) and transcript, in parallel subagents where the harness supports them.
4. **Interview** you, one question at a time (type `skip` or `stop` any time).
5. Write `orchestrate_eval_report.md` and `orchestrate_eval_scores.json` in your project folder.

Run one signal on its own:

| Skill | What it does |
|---|---|
| `orchestrate-judge-code` | Code Zip score + code map |
| `orchestrate-judge-csv` | Output CSV score (contract checks + LLM-as-judge + safety) |
| `orchestrate-judge-transcript` | Chat Transcript score |
| `orchestrate-interview` | Mock AI-judge interview |

Arguments are passed through, e.g. `/hackerrank-orchestrate:orchestrate-evaluate month=october skip interview`.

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
The repository root **is** the plugin (one source of truth, three manifests):
```
.claude-plugin/plugin.json + marketplace.json   Claude Code plugin + marketplace
.codex-plugin/plugin.json                       Codex plugin manifest
.agents/plugins/marketplace.json                Codex marketplace
.antigravity-plugin/plugin.json                 Antigravity plugin manifest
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

Not affiliated with HackerRank. Rubric descriptions are taken from HackerRank's published Orchestrate evaluation write-up.
