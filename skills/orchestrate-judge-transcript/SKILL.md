---
name: orchestrate-judge-transcript
description: Score the Chat Transcript signal of a HackerRank Orchestrate submission — how the participant directed their AI coding tool (architecture ownership, technical specificity, iteration & verification, safety awareness) — from log.txt, Claude Code or Codex session logs, or an agent-trace.zip. Use when asked to evaluate a HackerRank Orchestrate chat transcript, or when dispatched by orchestrate-evaluate.
---

# Chat Transcript judge

Shared resources live in `../orchestrate-evaluate/` (relative to this SKILL.md): `references/rubric_transcript.md`,
`references/result_schemas.md`, `scripts/extract_transcript.py`.

## Inputs
`MONTH`, `TRANSCRIPT_PATHS` (one or more: log.txt, Claude Code project dir or `*.jsonl`, Codex `rollout-*.jsonl`,
`agent-trace.zip`), `WORK`. Standalone: find them with `../orchestrate-evaluate/scripts/detect.py --root .`
(`transcript_candidates`). Use all candidates that belong to this project; ask the user if unsure.

## Procedure
1. Normalize:
   ```
   python3 ../orchestrate-evaluate/scripts/extract_transcript.py --out WORK/transcript.md PATH [PATH ...]
   ```
   Secrets are redacted automatically. If `turns` is 0, score every dimension ≤10, flag `transcript missing/empty`, and
   still write the result file.
2. Read `rubric_transcript.md`, skim `DATA_ROOT/problem_statement.md` if available (to recognize what good direction
   looks like for this month), then read `WORK/transcript.md` fully. For long transcripts read in chunks and keep notes
   per dimension as you go.
3. Focus on the **participant's** turns. Credit decisions, constraints, pushback, verification, and safety thinking that
   the participant expressed — not things the AI did unprompted.
4. Score with the anchors; each dimension needs ≥2 verbatim quotes with turn numbers. Note integrity issues under `flags`.
5. Add 2–4 `interview_probes` (moments worth asking about: accepted without testing, a pivot, a pushback).
6. Write `WORK/transcript_result.json` per `result_schemas.md`; run
   `python3 ../orchestrate-evaluate/scripts/score.py check --work WORK` and fix errors.

When dispatched as a subagent, reply with one status line. When standalone, show the dimension table, best and worst
moments (quoted), and 3 concrete tips for directing AI tools better.
