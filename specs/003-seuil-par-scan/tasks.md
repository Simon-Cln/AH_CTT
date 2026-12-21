# Tasks: Seuil d'évaluation par scan

**Input**: Design documents from `/specs/003-seuil-par-scan/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md, quickstart.md

**Tests**: inclus.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Ajouter `acquisition_id` aux tuiles du cas fabriqué et une variante à deux scans par panneau dans `tests/conftest.py`

---

## Phase 2: User Story 1 - Mesurer chaque défaut contre son propre scan (Priority: P1) 🎯 MVP

**Goal**: seuil par scan, agrégation par somme

**Independent Test**: deux scans d'échelles différentes → même résultat qu'évalués seuls

### Tests for User Story 1

- [ ] T002 [US1] Tests : invariance à l'échelle d'un scan, scan aux scores uniformément plus élevés, cas à un scan par lot inchangé, agrégation par somme, détail par scan, dans `tests/unit/test_evaluation.py`

### Implementation for User Story 1

- [ ] T003 [US1] Déterminer le seuil et la séparation globale par scan, agréger par panneau, lot et total, produire `scans`, dans `src/defect_detection/evaluation.py` (research.md R1, R3, R4 ; `data-model.md` `scans.operating_points`, `scans.auroc`, `folds.operating_points`, `folds.auroc`)

**Checkpoint**: la mesure ne mélange plus deux scans

---

## Phase 3: User Story 2 - Savoir ce qui n'a pas pu être mesuré (Priority: P2)

**Goal**: défauts des scans non mesurables écartés et décomptés

**Independent Test**: un scan sans tuile saine → défauts dans le décompte séparé

### Tests for User Story 2

- [ ] T004 [US2] Tests : scan sans tuile saine, scan sous le minimum, lot sans scan mesurable, lot mixte, total mesuré + écarté = total annoté, `min_healthy` invalide refusé, dans `tests/unit/test_evaluation.py`
- [ ] T005 [P] [US2] Tests du rapport : décompte des défauts écartés en tête, tableau par scan, dans `tests/unit/test_eval_report.py`

### Implementation for User Story 2

- [ ] T006 [US2] Écarter les défauts des scans non mesurables et produire `excluded` et `main.n_excluded` dans `src/defect_detection/evaluation.py` (research.md R2, R5 ; `data-model.md` `scans.measurable`, `excluded.n_defects`, `excluded.scans`, `Paramètres.min_healthy`)
- [ ] T007 [US2] Mettre à jour le rapport (défauts écartés, tableau par scan, retrait des alarmes sur tuiles non vérifiées) dans `src/defect_detection/eval_report.py`
- [ ] T008 [US2] Ajouter `--min-healthy` et le nombre de défauts écartés dans la ligne de résumé dans `src/defect_detection/eval_cli.py` (contracts/cli.md)

**Checkpoint**: le résultat dit ce qu'il mesure et ce qu'il écarte

---

## Phase 4: Polish & Cross-Cutting Concerns

- [ ] T009 Adapter les tests de bout en bout et les tests `slow` au nouveau résultat dans `tests/integration/test_eval_pipeline.py` et `tests/slow/test_real_eval.py`
- [ ] T010 Réévaluer `random`, `pixels`, `knn-dinov2-s14` et `probe-dinov2-s14` avec `--force`, lancer `uv run pytest -m slow`
- [ ] T011 [P] Consigner anciens et nouveaux chiffres dans `experiments/JOURNAL.md`, mettre à jour `README.md` et `CLAUDE.md`

## Dependencies & Execution Order

Setup → US1 → US2 → Polish. US2 s'appuie sur la notion de scan mesurable introduite avec US1.

## Implementation Strategy

MVP = phases 1 et 2. La phase 3 rend le résultat honnête sur ce qu'il écarte ; la phase 4 met à
jour les chiffres publiés.
