# Quickstart : valider la mesure localisée

Prérequis : socle produit, descripteurs en cache, `uv sync --group ml`.

## 1. Tests rapides

```
uv run pytest
```

Attendu : tous verts, dont le cas « bonne tuile, mauvais endroit » (SC-001), la borne à
tolérance nulle (SC-002), l'identité sans réactions (SC-003) et les refus (SC-004).

## 2. Mesurer le classifieur supervisé des deux façons

```
uv run --group ml python experiments/probe_dino.py
uv run defects-eval run --force \
    --scores data/processed/predictions/probe-dinov2-s14/scores.csv \
    --declaration data/processed/predictions/probe-dinov2-s14/declaration.json \
    --points data/processed/predictions/probe-dinov2-s14/points.csv
```

Attendu : code 0, en moins de 30 secondes (SC-006). La ligne de résumé et le rapport donnent la
mesure par tuile et la mesure localisée au même taux de fausses alarmes.

## 3. Sans réactions

Relancer la commande sans `--points` avec `--force` : le résultat ne contient pas de mesure
localisée et les autres chiffres sont inchangés (SC-003).

## 4. Contrôles sur les vraies données

```
uv run pytest -m slow
```

Attendu : tous verts.

## 5. Journal

`experiments/JOURNAL.md` donne les deux chiffres pour le classifieur supervisé (SC-005).
