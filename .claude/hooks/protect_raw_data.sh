#!/bin/bash
# PreToolUse : interdit toute modification de data/raw (données sources immuables).
input=$(cat)
tool=$(printf '%s' "$input" | jq -r '.tool_name // empty')

case "$tool" in
  Edit|Write|NotebookEdit)
    path=$(printf '%s' "$input" | jq -r '.tool_input.file_path // .tool_input.notebook_path // empty')
    if [[ "$path" == *"/data/raw/"* || "$path" == data/raw/* ]]; then
      echo "Bloqué : data/raw est immuable. Écris les données dérivées dans data/processed." >&2
      exit 2
    fi
    ;;
  Bash)
    cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
    if printf '%s' "$cmd" | grep -Eq '(^|[;&|[:space:]])(rm|mv|truncate|shred)[[:space:]][^;&|]*data/raw' \
       || printf '%s' "$cmd" | grep -Eq '>{1,2}[[:space:]]*[^[:space:]]*data/raw/'; then
      echo "Bloqué : cette commande modifie ou supprime des fichiers de data/raw (immuable). Si c'est voulu, demande à l'utilisateur de la lancer lui-même." >&2
      exit 2
    fi
    ;;
esac
exit 0
