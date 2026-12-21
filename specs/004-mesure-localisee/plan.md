# Implementation Plan: Mesure localisée des défauts retrouvés

**Branch**: `004-mesure-localisee` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

`defects-eval run` accepte un fichier optionnel de réactions (`--points`). Quand il est fourni,
le résultat contient un bloc `localized` calculé avec les mêmes scans mesurables, les mêmes
défauts et les mêmes taux que la mesure par tuile : le score d'une tuile y est le plus haut
score de ses réactions, et un défaut est retrouvé si une réaction au-dessus du seuil de son
scan tombe dans sa boîte élargie de la tolérance. Le classifieur supervisé exporte ses dix
réponses les plus fortes par tuile.

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy` ; aucune nouvelle

**Storage**: un CSV de réactions à côté des scores ; résultat dans le même `results.json`

**Testing**: `pytest`, cas fabriqués avec positions ; tests `slow` sur les vraies données

**Target Platform**: macOS Apple Silicon, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: évaluation complète en moins de 30 secondes

**Constraints**: sans `--points`, résultats identiques à 003 ; aucune écriture dans les données

**Scale/Scope**: environ 136 000 réactions (10 par tuile notée), 269 défauts, 16 scans annotés

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Lecture seule ; mêmes garde-fous. |
| II. Découpage par panneau entier | Oui | Inchangé. |
| III. Métriques honnêtes | Oui, renforcé | Une mesure plus stricte à côté de la première ; mêmes effectifs ; la tolérance est affichée ; les rectangles restent signalés comme grossiers. |
| IV. Reproductibilité | Oui | Calcul sans aléa ; tolérance consignée ; la production des réactions figure dans les paramètres déclarés. |
| V. Simplicité | Oui | Réutilise la règle de seuil et l'agrégation existantes ; aucun format binaire. |

Re-vérification après conception : inchangée.

## Project Structure

### Documentation (this feature)

```text
specs/004-mesure-localisee/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/cli.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/defect_detection/
├── evaluation.py     # validation des réactions, bloc `localized`
├── eval_report.py    # deux mesures côte à côte
└── eval_cli.py       # options --points et --tolerance

experiments/
└── probe_dino.py     # export des réactions (points.csv)

tests/
├── conftest.py                       # positions des tuiles et boîtes des défauts fabriqués
├── unit/test_evaluation.py
├── unit/test_eval_report.py
├── integration/test_eval_pipeline.py
└── slow/test_real_eval.py
```

**Structure Decision**: extension des modules existants ; aucun nouveau module.

## Complexity Tracking

Aucune violation à justifier.
