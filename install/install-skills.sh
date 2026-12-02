#!/usr/bin/env bash
# Install the HackerRank Orchestrate evaluator as plain Agent Skills (no plugin system needed).
#
#   curl -fsSL https://raw.githubusercontent.com/jash0803/hackerrank-orchestrate-evaluator/main/install/install-skills.sh | bash
#   bash install/install-skills.sh [--codex] [--claude] [--antigravity] [--grok] [--copilot]
#                                  [--opencode] [--dest DIR]                           # from a clone
#
# Default: ~/.agents/skills (read by Codex, Grok Build, GitHub Copilot, OpenCode),
# ~/.claude/skills (Claude Code), plus ~/.gemini/config/skills (Antigravity) when ~/.gemini exists.
set -euo pipefail

REPO="${ORCHESTRATE_EVAL_REPO:-jash0803/hackerrank-orchestrate-evaluator}"
REF="${ORCHESTRATE_EVAL_REF:-main}"
targets=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    --codex) targets+=("$HOME/.agents/skills") ;;
    --claude) targets+=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills") ;;
    --antigravity) targets+=("$HOME/.gemini/config/skills") ;;
    --grok) targets+=("${GROK_HOME:-$HOME/.grok}/skills") ;;
    --copilot) targets+=("$HOME/.copilot/skills") ;;
    --opencode) targets+=("${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills") ;;
    --dest) targets+=("$2"); shift ;;
    -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
if [[ ${#targets[@]} -eq 0 ]]; then
  targets=("$HOME/.agents/skills" "${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills")
  [[ -d "$HOME/.gemini" ]] && targets+=("$HOME/.gemini/config/skills")
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
src=""
if [[ -n "$script_dir" && -d "$script_dir/../skills" ]]; then
  src="$script_dir/../skills"
else
  tmp="$(mktemp -d)"
  trap 'rm -rf "$tmp"' EXIT
  echo "Downloading $REPO@$REF ..."
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/refs/heads/$REF" | tar -xz -C "$tmp"
  src="$(ls -d "$tmp"/*/skills 2>/dev/null | head -1)"
fi
[[ -d "$src" ]] || { echo "could not locate skills directory" >&2; exit 1; }

for dest in "${targets[@]}"; do
  mkdir -p "$dest"
  for skill in "$src"/orchestrate-*; do
    name="$(basename "$skill")"
    rm -rf "${dest:?}/$name"
    cp -R "$skill" "$dest/$name"
  done
  echo "Installed $(ls -d "$src"/orchestrate-* | wc -l | tr -d ' ') skills into $dest"
done
echo "Done. Start a new session and ask: \"evaluate my HackerRank Orchestrate submission\" (or invoke the orchestrate-evaluate skill)."
