# Tasks: Une liste de zones lisible

**Tests**: inclus.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: User Story 1 - Parcourir une liste courte (Priority: P1) 🎯 MVP

- [ ] T001 [US1] Tests : cases proches regroupées, groupes éloignés séparés, petite zone écartée, boîte englobant les cases, surface comptée sur les seules cases signalées, dans `tests/unit/test_detect.py`
- [ ] T002 [US1] Regrouper par voisinage élargi et écarter les petites zones dans `find_zones` de `src/defect_detection/detect.py`
- [ ] T003 [US1] Ajouter `--merge-distance` et `--min-cells` dans `src/defect_detection/detect_cli.py`

## Phase 2: User Story 2 - Savoir ce qui a été écarté (Priority: P2)

- [ ] T004 [US2] Tests : résumé (réglages, zones et cases écartées, invariant), réglages neutres identiques à avant, liste vide, réglages invalides refusés, dans `tests/unit/test_detect.py`
- [ ] T005 [US2] Compléter le résumé et n'encadrer que les zones listées dans `src/defect_detection/detect.py`

## Phase 3: Polish

- [ ] T006 Relancer l'outil sur `C_6`, vérifier SC-001 et SC-004, regarder la carte, lancer `uv run --group ml pytest -m slow`
- [ ] T007 [P] Mettre à jour `README.md`, `CLAUDE.md` et `experiments/JOURNAL.md`
