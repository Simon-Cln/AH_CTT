#!/bin/bash
# Stop : lance les tests rapides ; s'ils échouent, Claude doit corriger avant de s'arrêter.
input=$(cat)
# Évite la boucle infinie : si on est déjà relancé par ce hook, on laisse passer.
[[ "$(printf '%s' "$input" | jq -r '.stop_hook_active // false')" == "true" ]] && exit 0

cd "$CLAUDE_PROJECT_DIR" || exit 0
# Rien à tester si aucun fichier Python n'a changé depuis le dernier commit.
if git rev-parse HEAD >/dev/null 2>&1 \
   && [[ -z "$(git status --porcelain -- '*.py' pyproject.toml)" ]]; then
  exit 0
fi

out=$(uv run --quiet pytest -x 2>&1)
code=$?
# 0 = succès, 5 = aucun test collecté
if [[ $code -ne 0 && $code -ne 5 ]]; then
  echo "Les tests rapides échouent :" >&2
  echo "$out" | tail -40 >&2
  exit 2
fi
exit 0
