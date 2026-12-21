# Tasks: Outil de détection de défauts sur un scan

**Input**: Design documents from `/specs/006-outil-detection/`

**Tests**: inclus.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Déclarer le script `defects-detect = "defect_detection.detect_cli:main"` dans `pyproject.toml`, puis `uv sync`
- [ ] T002 [P] Déplacer le descripteur DINOv2 dans `src/defect_detection/describe.py` (chargement de `torch` et `timm` à l'usage) et le réutiliser dans `experiments/common.py`

---

## Phase 2: User Story 1 - Obtenir la carte des zones suspectes d'un scan (Priority: P1) 🎯 MVP

### Tests for User Story 1

- [ ] T003 [US1] Tests avec descripteur factice : carte de réponse, cases hors pièce jamais signalées, zones classées et dans l'image, carte, liste et résumé écrits, deux exécutions identiques, scan inchangé, fichier absent ou trop petit, dans `tests/unit/test_detect.py`

### Implementation for User Story 1

- [ ] T004 [US1] Écrire la carte de réponse (tuiles, recouvrement, cases hors pièce) dans `src/defect_detection/detect.py` (research.md R4, R6)
- [ ] T005 [US1] Écrire le regroupement en zones et leur classement dans `src/defect_detection/detect.py` (research.md R5 ; `data-model.md` `zones.csv.rank`, `zones.csv.x0`, `zones.csv.area_px`, `zones.csv.score`)
- [ ] T006 [US1] Écrire le rendu de la carte et l'écriture des trois fichiers dans `src/defect_detection/detect.py` (`data-model.md` `resume.json.reading`, `resume.json.warnings`)
- [ ] T007 [US1] Écrire la commande `defects-detect scan` dans `src/defect_detection/detect_cli.py` (contracts/cli.md)

**Checkpoint**: un scan donne une carte, une liste et un résumé

---

## Phase 3: User Story 2 - Choisir combien de surface regarder (Priority: P2)

### Tests for User Story 2

- [ ] T008 [US2] Tests : seuil par part de surface, part signalée jamais supérieure à la part demandée, surface d'un réglage large contenant celle d'un réglage strict, part invalide refusée, rien à signaler, dans `tests/unit/test_detect.py`

### Implementation for User Story 2

- [ ] T009 [US2] Écrire le seuil par part de surface et l'option `--share` dans `src/defect_detection/detect.py` et `src/defect_detection/detect_cli.py` (research.md R3 ; `data-model.md` `resume.json.share_requested`, `resume.json.share_flagged`, `resume.json.threshold`)

**Checkpoint**: l'inspecteur règle sa charge de travail

---

## Phase 4: User Story 3 - Préparer le modèle à partir des données disponibles (Priority: P3)

### Tests for User Story 3

- [ ] T010 [US3] Tests : modèle absent refusé avec la commande à lancer, modèle relu avec ses informations, avertissement quand le panneau du scan a servi à l'apprentissage, dans `tests/unit/test_detect.py`

### Implementation for User Story 3

- [ ] T011 [US3] Écrire la lecture du modèle et l'avertissement « panneau déjà vu » dans `src/defect_detection/detect.py` (`data-model.md` `model.json.training`, `model.json.cross_validation`)
- [ ] T012 [US3] Ajouter `--final` à `experiments/probe_dino.py` : apprentissage sur tous les lots, écriture de `model.npz` et `model.json` (research.md R2)

**Checkpoint**: le modèle final existe et l'outil s'en sert

---

## Phase 5: Polish & Cross-Cutting Concerns

- [ ] T013 Produire le modèle final, lancer l'outil sur un scan jamais annoté et sur un scan annoté, mesurer la durée, regarder les cartes
- [ ] T014 [P] Écrire le test `slow` (vraie commande sur un vrai scan, invariants, données brutes inchangées) dans `tests/slow/test_real_detect.py`
- [ ] T015 [P] Mettre à jour `README.md`, `CLAUDE.md` et `experiments/JOURNAL.md`

## Dependencies & Execution Order

Setup → US1 → US2 → US3 → Polish. US2 et US3 complètent `detect.py`.
