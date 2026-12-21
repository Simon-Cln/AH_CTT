# Implementation Plan: Seuil d'évaluation par scan

**Branch**: `003-seuil-par-scan` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

Dans `evaluation.py`, l'unité de détermination du seuil passe du lot au scan. Les mesures par
panneau, par lot et au total deviennent des sommes sur les scans mesurables. Les défauts des
scans non mesurables sont décomptés à part. Le rapport gagne un tableau par scan et un
décompte des défauts écartés.

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy` ; aucune nouvelle

**Storage**: inchangé (`data/processed/evaluations`)

**Testing**: `pytest`, tests rapides sur cas fabriqués, tests `slow` sur les vraies données

**Target Platform**: macOS Apple Silicon, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: une évaluation en moins de 10 secondes

**Constraints**: aucune écriture dans les données ; sorties identiques d'une exécution à l'autre

**Scale/Scope**: 33 scans dont 16 annotés ; 15 mesurables aujourd'hui

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Aucun changement d'accès aux données. |
| II. Découpage par panneau entier | Oui | Le découpage reste imposé ; le seuil par scan n'y touche pas. |
| III. Métriques honnêtes | Oui, renforcé | Supprime une comparaison entre scans d'aspect différent ; les défauts écartés sont décomptés en tête du rapport. |
| IV. Reproductibilité | Oui | Calcul sans aléa ; le paramètre `min_healthy` est consigné dans le résultat. |
| V. Simplicité | Oui | Une seule unité de seuil au lieu de deux ; pas de dépendance. |

Changement de protocole : conformément à la constitution, les résultats antérieurs sont
recalculés et les anciens chiffres marqués comme obsolètes dans le journal.

Re-vérification après conception : inchangée.

## Project Structure

### Documentation (this feature)

```text
specs/003-seuil-par-scan/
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
├── evaluation.py     # seuil par scan, agrégation, défauts non mesurables
├── eval_report.py    # tableau par scan, décompte des défauts écartés
└── eval_cli.py       # option --min-healthy

tests/
├── conftest.py                       # cas fabriqués : identifiant de scan sur chaque tuile
├── unit/test_evaluation.py
├── unit/test_eval_report.py
├── integration/test_eval_pipeline.py
└── slow/test_real_eval.py
```

**Structure Decision**: modification de modules existants ; aucun nouveau module.

## Complexity Tracking

Aucune violation à justifier.
