# Tasks: Mesure localisée des défauts retrouvés

**Input**: Design documents from `/specs/004-mesure-localisee/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md, quickstart.md

**Tests**: inclus.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Donner une position (`x`, `y`, `size`) aux tuiles du cas fabriqué et une boîte à chaque défaut, avec un générateur de réactions, dans `tests/conftest.py`

---

## Phase 2: User Story 1 - Savoir si le détecteur réagit au bon endroit (Priority: P1) 🎯 MVP

**Goal**: mesure localisée à côté de la mesure par tuile

**Independent Test**: bonne tuile, mauvais endroit → retrouvé par tuile, manqué en localisé

### Tests for User Story 1

- [ ] T002 [US1] Tests : réaction sur le défaut, hors du défaut, dans la tolérance, venue d'une tuile voisine, plusieurs réactions sur un défaut, borne à tolérance nulle, dans `tests/unit/test_evaluation.py`

### Implementation for User Story 1

- [ ] T003 [US1] Calculer le bloc `localized` (score localisé par tuile, défauts retrouvés par position, agrégation par scan, panneau, lot, total) dans `src/defect_detection/evaluation.py` (research.md R2, R3 ; `data-model.md` `localized.classes`, `localized.main`, `localized.tolerance`)

**Checkpoint**: la mesure localisée est calculable depuis Python

---

## Phase 3: User Story 2 - Garder des fausses alarmes comparables (Priority: P2)

**Goal**: seuils localisés par scan, mêmes taux, mêmes scans

### Tests for User Story 2

- [ ] T004 [US2] Tests : taux atteint jamais supérieur au taux demandé par scan, tuile saine sans réaction jamais en alarme, scan non mesurable écarté des deux mesures, mêmes effectifs, dans `tests/unit/test_evaluation.py`

### Implementation for User Story 2

- [ ] T005 [US2] Déterminer les seuils localisés par scan et produire `localized.scans`, ignorer les réactions hors périmètre, dans `src/defect_detection/evaluation.py` (research.md R2, R4 ; `data-model.md` `localized.scans`, `localized.n_points`, `localized.n_ignored`)

**Checkpoint**: les deux mesures se lisent au même taux de fausses alarmes

---

## Phase 4: User Story 3 - Refuser des réactions invalides (Priority: P3)

**Goal**: mêmes garanties d'entrée que pour les scores

### Tests for User Story 3

- [ ] T006 [US3] Tests : tuile inconnue, position hors tuile, score invalide, tolérance négative ; sans réactions, résultat identique à avant, dans `tests/unit/test_evaluation.py`
- [ ] T007 [P] [US3] Tests du rapport : deux mesures côte à côte, tolérance affichée, mention quand la mesure localisée n'est pas demandée, dans `tests/unit/test_eval_report.py`

### Implementation for User Story 3

- [ ] T008 [US3] Valider les réactions et la tolérance dans `src/defect_detection/evaluation.py` (`data-model.md` `Réactions.tile_id`, `Réactions.x`, `Réactions.y`, `Réactions.score`, `Paramètres.tolerance`)
- [ ] T009 [US3] Ajouter `--points` et `--tolerance`, la lecture de `annotations.json` et la ligne de résumé à deux mesures dans `src/defect_detection/eval_cli.py` (contracts/cli.md)
- [ ] T010 [US3] Présenter les deux mesures côte à côte dans `src/defect_detection/eval_report.py`

**Checkpoint**: la commande accepte, refuse et rapporte

---

## Phase 5: Polish & Cross-Cutting Concerns

- [ ] T011 Exporter les 10 réponses les plus fortes par tuile dans `experiments/probe_dino.py` (research.md R5)
- [ ] T012 Compléter les tests de bout en bout et `slow` dans `tests/integration/test_eval_pipeline.py` et `tests/slow/test_real_eval.py`
- [ ] T013 Mesurer le classifieur supervisé des deux façons, lancer `uv run pytest -m slow`
- [ ] T014 [P] Consigner les deux chiffres dans `experiments/JOURNAL.md`, mettre à jour `README.md` et `CLAUDE.md`

## Dependencies & Execution Order

Setup → US1 → US2 → US3 → Polish. US2 et US3 complètent le calcul introduit par US1 dans le
même module.

## Implementation Strategy

MVP = phases 1 et 2. Les phases 3 et 4 rendent la mesure comparable et sûre ; la phase 5
l'applique au classifieur supervisé.
