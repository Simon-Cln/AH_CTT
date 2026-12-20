# Implementation Plan: Protocole d'évaluation de la détection de défauts

**Branch**: `002-protocole-evaluation` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

## Summary

Un protocole unique pour mesurer n'importe quel détecteur à partir d'un score par tuile : il
vérifie la déclaration et la couverture, détermine un seuil par lot sur les tuiles saines,
compte les défauts retrouvés, et produit un fichier de résultats et un rapport. Deux références
sans apprentissage (`random`, `pixels`) passent par le même chemin.

Approche : un module de calcul pur (`evaluation.py`), un module de références
(`baselines.py`), un module de rapport, et une commande `defects-eval`. Aucune nouvelle
dépendance.

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy`, `pillow` (déjà présentes) ; aucune nouvelle

**Storage**: CSV et JSON dans `data/processed/predictions` et `data/processed/evaluations`

**Testing**: `pytest` ; tests rapides sur tableaux fabriqués et jeu synthétique, tests `slow`
sur les vraies données

**Target Platform**: macOS Apple Silicon, 24 Go de mémoire, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: les deux références produites et évaluées en moins de 10 minutes ;
une évaluation seule en moins de 10 secondes

**Constraints**: aucune écriture dans `data/raw` ni dans les produits du socle ; sorties
identiques d'une exécution à l'autre ; aucun résultat écrit en cas de refus

**Scale/Scope**: 40 824 tuiles, 269 défauts, 1 159 liens tuile – défaut, 5 lots, 10 panneaux

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Lecture seule ; garde-fou de `io.ensure_outside` réutilisé ; test `slow` sur l'état de `data/raw` et des produits du socle. Résultats hors git. |
| II. Découpage par panneau entier | Oui | Le découpage en vigueur est imposé ; un autre découpage est refusé ; l'attestation de validation croisée par panneau est obligatoire. |
| III. Métriques honnêtes | Oui | Effectifs à côté de chaque chiffre ; tuiles non vérifiées comptées à part ; corrosion séparée des autres classes ; variabilité entre lots ; mention d'effectif faible ; aucune mesure au pixel. |
| IV. Reproductibilité | Oui | Déclaration obligatoire (méthode, paramètres, version du code, graine, découpage) recopiée dans le résultat ; calcul sans aléa. |
| V. Simplicité | Oui | Deux références sans apprentissage mesurées d'abord ; aucune dépendance ajoutée ; la référence `pixels` lit les scans par bandes. |

Re-vérification après conception (Phase 1) : inchangée.

## Project Structure

### Documentation (this feature)

```text
specs/002-protocole-evaluation/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── cli.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/defect_detection/
├── evaluation.py     # vérifications, seuils par lot, défauts retrouvés, agrégation
├── eval_report.py    # rapport lisible d'un résultat
├── baselines.py      # références random et pixels, déclaration, version du code
└── eval_cli.py       # commande defects-eval

tests/
├── unit/
│   ├── test_evaluation.py
│   ├── test_eval_report.py
│   └── test_baselines.py
├── integration/
│   └── test_eval_pipeline.py
└── slow/
    └── test_real_eval.py
```

**Structure Decision**: mêmes conventions que la fonctionnalité 001 : un module par
responsabilité dans `src/defect_detection`, une commande dédiée déclarée dans `pyproject.toml`.

## Complexity Tracking

Aucune violation à justifier.
