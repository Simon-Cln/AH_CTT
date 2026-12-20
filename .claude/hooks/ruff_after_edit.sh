#!/bin/bash
# PostToolUse : formate et vérifie chaque fichier Python que Claude vient d'écrire.
input=$(cat)
path=$(printf '%s' "$input" | jq -r '.tool_input.file_path // empty')
[[ "$path" == *.py && -f "$path" ]] || exit 0

cd "$CLAUDE_PROJECT_DIR" || exit 0
uv run --quiet ruff format --quiet "$path" 2>/dev/null
if ! out=$(uv run --quiet ruff check --fix --quiet "$path" 2>&1); then
  echo "ruff signale des problèmes dans $path :" >&2
  echo "$out" >&2
  exit 2
fi
exit 0
