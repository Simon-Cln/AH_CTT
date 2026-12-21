# Tasks: Mesurer la détection de tous les défauts

**Input**: Design documents from `/specs/005-tous-defauts/`

**Tests**: inclus.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: User Story 1 - Mesurer la détection des défauts, tous types confondus (Priority: P1) 🎯 MVP

### Tests for User Story 1

- [ ] T001 [US1] Tests : groupe `tous` en tête de `classes`, mesure principale sur tous les défauts, somme des types égale au groupe `tous` (par tuile et localisée), `main_group="corrosion"` identique à avant, groupe inconnu refusé, dans `tests/unit/test_evaluation.py`

### Implementation for User Story 1

- [ ] T002 [US1] Ajouter le groupe `tous` aux mesures et rendre la mesure principale paramétrable dans `src/defect_detection/evaluation.py` (research.md R1 ; `data-model.md` `Paramètres.main_group`, `classes`, `main`, `localized.main`, `excluded.n_defects`)
- [ ] T003 [US1] Ajouter `--main-group` dans `src/defect_detection/eval_cli.py` (contracts/cli.md)

**Checkpoint**: la mesure principale porte sur tous les défauts

---

## Phase 2: User Story 2 - Des rapports qui ne prétendent pas plus qu'ils ne savent (Priority: P2)

### Tests for User Story 2

- [ ] T004 [P] [US2] Tests du rapport : mesure principale sans mention de type, taux nommé « tuiles sans annotation signalées », aucune occurrence de « fausse alarme », dans `tests/unit/test_eval_report.py`

### Implementation for User Story 2

- [ ] T005 [US2] Changer le vocabulaire et la présentation dans `src/defect_detection/eval_report.py` et dans la ligne de résumé de `src/defect_detection/eval_cli.py` (research.md R3)

**Checkpoint**: les rapports disent ce qu'ils mesurent

---

## Phase 3: Polish & Cross-Cutting Concerns

- [ ] T006 Adapter les tests de bout en bout et `slow` dans `tests/integration/test_eval_pipeline.py` et `tests/slow/test_real_eval.py`
- [ ] T007 Ajouter `--target all` à `experiments/probe_dino.py` (research.md R4)
- [ ] T008 Réévaluer les méthodes mesurées, apprendre et mesurer un détecteur sur tous les types, lancer `uv run pytest -m slow`
- [ ] T009 [P] Consigner les chiffres dans `experiments/JOURNAL.md`, mettre à jour `README.md` et `CLAUDE.md`

## Dependencies & Execution Order

US1 → US2 → Polish.
