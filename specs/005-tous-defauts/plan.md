# Implementation Plan: Mesurer la détection de tous les défauts

**Branch**: `005-tous-defauts` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

Le groupe « tous » (tous les défauts mesurables) devient une entrée de `classes` comme les
autres, et sert de mesure principale par défaut. Une option `--main-group` permet de retrouver
l'ancienne mesure. Le rapport change de vocabulaire. Le classifieur d'expérience peut apprendre
sur tous les types (`--target all`).

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy` ; aucune nouvelle

**Storage**: inchangé

**Testing**: `pytest`, cas fabriqués à plusieurs types ; tests `slow` sur les vraies données

**Target Platform**: macOS Apple Silicon, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: inchangés

**Constraints**: avec `--main-group corrosion`, chiffres identiques à 004

**Scale/Scope**: 269 défauts annotés, 206 mesurables sur 9 panneaux

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Inchangé. |
| II. Découpage par panneau entier | Oui | Inchangé. |
| III. Métriques honnêtes | Oui, avec un amendement à proposer | Le vocabulaire cesse d'affirmer qu'une alerte hors annotation est fausse. Le principe III demande de rapporter la corrosion séparément : le détail par type reste produit, mais n'est plus la mesure principale. Voir Complexity Tracking. |
| IV. Reproductibilité | Oui | Le groupe principal est consigné dans le résultat. |
| V. Simplicité | Oui | Un groupe de plus dans une structure existante. |

Changement de protocole : les résultats antérieurs sont recalculés ; les anciens chiffres
restent dans le journal, marqués comme tels.

## Project Structure

### Documentation (this feature)

```text
specs/005-tous-defauts/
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
├── evaluation.py     # groupe « tous » dans classes, mesure principale paramétrable
├── eval_report.py    # vocabulaire, mesure principale tous types
└── eval_cli.py       # option --main-group, ligne de résumé

experiments/
└── probe_dino.py     # option --target all

tests/
├── unit/test_evaluation.py
├── unit/test_eval_report.py
├── integration/test_eval_pipeline.py
└── slow/test_real_eval.py
```

**Structure Decision**: extension des modules existants.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Principe III : « la corrosion MUST être rapportée séparément des autres classes » n'est plus la mesure mise en avant | Décision de l'utilisateur : trouver les défauts sans distinguer leur type | Garder la corrosion comme mesure principale ne répondrait pas à l'objectif fixé ; le détail par type, corrosion comprise, reste dans chaque résultat, donc la lettre du principe est respectée |
