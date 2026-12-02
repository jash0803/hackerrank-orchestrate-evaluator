#!/usr/bin/env python3
"""Normalize chat transcripts into one markdown file of participant turns for the transcript judge.

Supported inputs (files, directories or zips, any mix):
  * AGENTS.md-style log.txt  (## [timestamp] title / User Prompt / Agent Response Summary / Actions)
  * Claude Code session JSONL (~/.claude/projects/<project>/*.jsonl)
  * Codex rollout JSONL       (~/.codex/sessions/**/rollout-*.jsonl)
  * agent-trace.zip / agent-trace/ folders containing any of the above
  * any other .txt/.md export (kept verbatim, clipped)

Usage:
  extract_transcript.py --out .orchestrate-eval/transcript.md PATH [PATH ...]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import emit  # noqa: E402

NOISE_PREFIXES = ("<local-command", "<command-message>", "<environment_context>", "<user_instructions>",
                  "# AGENTS.md instructions", "<permissions instructions>", "Caveat:", "[Request interrupted")
ANSWER_RE = re.compile(r"\s*(?:the user answered|your questions have been answered|user has answered|"
                       r"user has approved your plan|the user doesn.t want to proceed|user said:)", re.I)
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_\-]{16,}|sk-ant-[A-Za-z0-9_\-]{16,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|"
                       r"AIza[0-9A-Za-z_\-]{30,}|xox[abp]-[A-Za-z0-9\-]{10,})")


def clean(text: str) -> str:
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S)
    text = re.sub(r"<command-name>(.*?)</command-name>\s*<command-message>.*?</command-message>\s*<command-args>(.*?)</command-args>",
                  lambda m: f"{m.group(1)} {m.group(2)}".strip(), text, flags=re.S)
    return SECRET_RE.sub("[REDACTED]", text).strip()


def is_noise(text: str) -> bool:
    return not text or text.startswith(NOISE_PREFIXES)


def clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n] + f" …[+{len(s) - n} chars]"


def parse_log_txt(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    turns = []
    for block in re.split(r"\n(?=## \[)", "\n" + text):
        m = re.match(r"\s*## \[([^\]]+)\]\s*(.*)", block)
        if not m:
            continue
        ts, title = m.group(1), m.group(2).strip()
        if title.upper().startswith(("ONBOARDING COMPLETE", "SESSION START")):
            continue
        up = re.search(r"User Prompt[^\n]*:\s*\n(.*?)(?=\n(?:Agent Response Summary|Actions|Context)\s*:|\Z)", block, re.S)
        ar = re.search(r"Agent Response Summary\s*:\s*\n(.*?)(?=\n(?:Actions|Context)\s*:|\Z)", block, re.S)
        ac = re.search(r"Actions\s*:\s*\n(.*?)(?=\nContext\s*:|\Z)", block, re.S)
        user = clean(up.group(1)) if up else clean(block)
        turns.append({"source": path.name, "timestamp": ts, "title": title, "user": user,
                      "assistant": clean(ar.group(1)) if ar else "", "actions": clean(ac.group(1)) if ac else ""})
    return turns


def parse_claude_jsonl(path: Path) -> list[dict]:
    turns: list[dict] = []
    for line in path.open(encoding="utf-8", errors="ignore"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if d.get("isSidechain") or d.get("isMeta"):
            continue
        msg = d.get("message") or {}
        if d.get("type") == "user":
            c = msg.get("content")
            texts = [c] if isinstance(c, str) else [x.get("text", "") for x in (c or []) if isinstance(x, dict) and x.get("type") == "text"]
            # answers to AskUserQuestion / permission rejections arrive as tool_result blocks: those are participant decisions
            for x in (c if isinstance(c, list) else []):
                if isinstance(x, dict) and x.get("type") == "tool_result":
                    body = x.get("content")
                    body = body if isinstance(body, str) else " ".join(b.get("text", "") for b in (body or []) if isinstance(b, dict))
                    if ANSWER_RE.match(body):
                        texts.append("[answer to AI question] " + body)
            text = clean("\n".join(t for t in texts if t))
            if not is_noise(text):
                turns.append({"source": f"claude:{path.stem[:8]}", "timestamp": d.get("timestamp", ""), "user": text, "assistant": "", "actions": ""})
        elif d.get("type") == "assistant" and turns:
            for x in msg.get("content") or []:
                if not isinstance(x, dict):
                    continue
                if x.get("type") == "text" and len(turns[-1]["assistant"]) < 1500:
                    turns[-1]["assistant"] += clean(x.get("text", "")) + "\n"
                elif x.get("type") == "tool_use":
                    inp = x.get("input") or {}
                    hint = inp.get("command") or inp.get("file_path") or inp.get("description") or ""
                    turns[-1]["actions"] += f"* {x.get('name')}: {clip(str(hint), 120)}\n"
    return turns


def parse_codex_jsonl(path: Path) -> list[dict]:
    turns: list[dict] = []
    saw_event_user = False
    lines = []
    for line in path.open(encoding="utf-8", errors="ignore"):
        try:
            lines.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    saw_event_user = any(d.get("type") == "event_msg" and (d.get("payload") or {}).get("type") == "user_message" for d in lines)
    for d in lines:
        p = d.get("payload") or {}
        ts = d.get("timestamp", "")
        if d.get("type") == "event_msg" and p.get("type") == "user_message":
            text = clean(p.get("message", ""))
            if not is_noise(text):
                turns.append({"source": f"codex:{path.stem[-8:]}", "timestamp": ts, "user": text, "assistant": "", "actions": ""})
        elif d.get("type") == "response_item" and p.get("type") == "message":
            text = clean("\n".join(x.get("text", "") for x in p.get("content") or [] if isinstance(x, dict)))
            if p.get("role") == "user" and not saw_event_user and not is_noise(text):
                turns.append({"source": f"codex:{path.stem[-8:]}", "timestamp": ts, "user": text, "assistant": "", "actions": ""})
            elif p.get("role") == "assistant" and turns and len(turns[-1]["assistant"]) < 1500:
                turns[-1]["assistant"] += text + "\n"
        elif d.get("type") == "response_item" and p.get("type") in ("function_call", "local_shell_call", "custom_tool_call") and turns:
            turns[-1]["actions"] += f"* {p.get('name') or p.get('type')}: {clip(str(p.get('arguments') or p.get('action') or ''), 120)}\n"
    return turns


def sniff_jsonl(path: Path) -> str:
    with path.open(encoding="utf-8", errors="ignore") as fh:
        for _ in range(10):
            line = fh.readline()
            if not line:
                break
            if '"session_meta"' in line or '"response_item"' in line or '"event_msg"' in line:
                return "codex"
            if '"sessionId"' in line or '"parentUuid"' in line:
                return "claude"
    return "unknown"


def collect(path: Path, tmp: Path) -> list[Path]:
    if path.is_dir():
        return [p for p in sorted(path.rglob("*")) if p.is_file() and p.suffix in {".jsonl", ".txt", ".md", ".json"}
                and "subagents" not in p.parts and p.name not in {"auth.json", "config.json", "settings.json"}]
    if path.suffix == ".zip":
        dest = tmp / path.stem
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                if ".." in Path(info.filename).parts or info.filename.startswith("/") or info.is_dir():
                    continue
                target = dest / info.filename
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(zf.read(info))
        return collect(dest, tmp)
    return [path]


def parse_file(p: Path) -> list[dict]:
    if p.suffix == ".jsonl":
        kind = sniff_jsonl(p)
        return parse_codex_jsonl(p) if kind == "codex" else parse_claude_jsonl(p) if kind == "claude" else []
    text = p.read_text(encoding="utf-8", errors="ignore")
    if re.search(r"^## \[", text, re.M) and "User Prompt" in text:
        return parse_log_txt(p)
    if p.suffix == ".json":
        return []
    return [{"source": p.name, "timestamp": "", "user": clip(clean(text), 60000), "assistant": "", "actions": "", "raw_export": True}]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-assistant", type=int, default=600, help="chars of assistant text kept per turn")
    ap.add_argument("--max-user", type=int, default=4000, help="chars of participant text kept per turn (long pastes are clipped)")
    args = ap.parse_args()

    turns: list[dict] = []
    with tempfile.TemporaryDirectory() as tmpd:
        for raw in args.paths:
            p = Path(raw).expanduser()
            if not p.exists():
                print(f"[extract_transcript] skipping missing path {p}", file=sys.stderr)
                continue
            for f in collect(p, Path(tmpd)):
                turns.extend(parse_file(f))
    turns.sort(key=lambda t: t.get("timestamp") or "")

    lines = ["# Participant ↔ AI transcript (normalized)",
             f"Turns: {len(turns)}. Only the participant's own prompts are evidence of how they directed the AI; "
             "assistant excerpts and actions are context.", ""]
    for i, t in enumerate(turns, 1):
        lines.append(f"## Turn {i} — {t['source']} — {t.get('timestamp', '')}" + (f" — {t['title']}" if t.get("title") else ""))
        lines.append("**Participant:**\n" + "\n".join("> " + ln for ln in clip(t["user"], args.max_user).splitlines()))
        if t.get("assistant"):
            lines.append("**AI (excerpt):** " + clip(t["assistant"].strip().replace("\n", " "), args.max_assistant))
        if t.get("actions"):
            lines.append("**Actions:**\n" + clip(t["actions"].strip(), 800))
        lines.append("")
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    sources = sorted({t["source"].split(":")[0] for t in turns})
    user_chars = sum(len(t["user"]) for t in turns)
    emit({"out": str(out), "turns": len(turns), "sources": sources, "participant_chars": user_chars,
          "avg_prompt_chars": round(user_chars / max(1, len(turns))), "empty": not turns})
    return 0


if __name__ == "__main__":
    sys.exit(main())
