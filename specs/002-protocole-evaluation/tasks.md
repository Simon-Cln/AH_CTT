# Tasks: Protocole d'évaluation de la détection de défauts

**Input**: Design documents from `/specs/002-protocole-evaluation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md, quickstart.md

**Tests**: inclus (exigés par le plan et le quickstart).

**Organization**: tâches regroupées par user story.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 Déclarer le script `defects-eval = "defect_detection.eval_cli:main"` dans `pyproject.toml`, puis `uv sync`

---

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T002 Écrire dans `tests/conftest.py` une fabrique de cas d'évaluation en mémoire (tuiles, liens, découpage, scores, déclaration) pour des scénarios au résultat connu
- [X] T003 Écrire le chargement des entrées du socle (tuiles, liens, découpage en vigueur) et la structure interne par lot dans `src/defect_detection/evaluation.py`

**Checkpoint**: fondations prêtes

---

## Phase 3: User Story 1 - Mesurer un détecteur de façon fiable (Priority: P1) 🎯 MVP

**Goal**: mesure principale par lot, par panneau, moyenne et variabilité, avec effectifs

**Independent Test**: scores fabriqués (parfait, inversé, constant) → valeurs exactes attendues

### Tests for User Story 1

- [X] T004 [P] [US1] Tests de la règle de seuil (nombre d'alarmes autorisé, ex æquo, absence de seuil, taux atteint) et de son invariance aux transformations croissantes dans `tests/unit/test_evaluation.py`
- [X] T005 [P] [US1] Tests des mesures (détecteur parfait, inversé, constant ; défaut sur plusieurs tuiles compté une fois ; tuiles non vérifiées à part ; tuiles hors pièce sans effet ; seuils par lot ; agrégation et effectifs) dans `tests/unit/test_evaluation.py`

### Implementation for User Story 1

- [X] T006 [US1] Écrire la détermination du seuil par lot dans `src/defect_detection/evaluation.py` (research.md R1 ; `data-model.md` `Lot.operating_points`, `Lot.evaluable`)
- [X] T007 [US1] Écrire le comptage des défauts retrouvés, par lot et par panneau, et l'agrégation de la mesure principale dans `src/defect_detection/evaluation.py` (research.md R3 ; `data-model.md` `Groupe de classes.by_rate`, `Groupe de classes.by_fold`, `Groupe de classes.by_panel`, `Lot.n_healthy`)
- [X] T008 [US1] Écrire `evaluate(...)`, qui assemble le résultat complet sans rien écrire, dans `src/defect_detection/evaluation.py` (contracts/cli.md, Interface Python)

**Checkpoint**: la mesure principale est calculable depuis Python

---

## Phase 4: User Story 2 - Refuser un résultat non fiable (Priority: P2)

**Goal**: aucune mesure sur une entrée douteuse

**Independent Test**: chaque entrée invalide → refus motivé, aucun fichier

### Tests for User Story 2

- [X] T009 [P] [US2] Tests des refus (découpage périmé, tuile manquante, inconnue, en double, score invalide, chaque champ de déclaration manquant ou mal formé, attestation absente) dans `tests/unit/test_evaluation.py`

### Implementation for User Story 2

- [X] T010 [US2] Écrire la validation de la déclaration et des scores, avec messages précis, dans `src/defect_detection/evaluation.py` (`data-model.md` `Déclaration.split_id`, `Déclaration.method`, `Déclaration.params`, `Déclaration.code_version`, `Déclaration.seed`, `Déclaration.cross_validated`, `Scores.tile_id`, `Scores.score`)
- [X] T011 [US2] Écrire la commande `defects-eval run` (lecture des fichiers, refus sans écriture, non-écrasement sauf `--force`, codes de sortie) dans `src/defect_detection/eval_cli.py` (contracts/cli.md)

**Checkpoint**: la commande évalue ou refuse proprement

---

## Phase 5: User Story 3 - Situer un résultat par rapport à des références (Priority: P3)

**Goal**: références `random` et `pixels` passant par le même protocole

**Independent Test**: produire et évaluer les deux références sur le jeu synthétique

### Tests for User Story 3

- [X] T012 [P] [US3] Tests des références (`random` reproductible et couvrant toutes les tuiles ; `pixels` sans annotation ni statut, plus élevé sur une tuile portant une tache sombre ; déclaration complète) dans `tests/unit/test_baselines.py`

### Implementation for User Story 3

- [X] T013 [US3] Écrire les références `random` et `pixels`, la déclaration et la version du code dans `src/defect_detection/baselines.py` (research.md R6 et R8)
- [X] T014 [US3] Écrire la commande `defects-eval baseline` dans `src/defect_detection/eval_cli.py` (contracts/cli.md)

**Checkpoint**: les deux références existent

---

## Phase 6: User Story 4 - Lire la courbe complète et les autres classes (Priority: P4)

**Goal**: courbe sur grille fixe, séparation globale, autres classes à part, rapport lisible

**Independent Test**: courbe croissante, classes séparées, mention d'effectif faible

### Tests for User Story 4

- [X] T015 [P] [US4] Tests de la courbe (croissante), de la séparation globale (1, 0, 0,5 sur cas connus, ex æquo), des classes séparées et de la mention d'effectif faible dans `tests/unit/test_evaluation.py`
- [X] T016 [P] [US4] Tests du rapport (mesure principale en tête, effectifs à côté de chaque chiffre, découpage, déclaration, avertissements) dans `tests/unit/test_eval_report.py`

### Implementation for User Story 4

- [X] T017 [US4] Écrire la courbe, la séparation globale et les groupes de classes dans `src/defect_detection/evaluation.py` (research.md R4 et R5 ; `data-model.md` `Lot.auroc`, `Groupe de classes.low_count`)
- [X] T018 [US4] Écrire le rapport lisible dans `src/defect_detection/eval_report.py` et le brancher dans `defects-eval run`

**Checkpoint**: résultat et rapport complets

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T019 Écrire le test de bout en bout sur jeu synthétique (références, évaluation, reproductibilité, refus sans fichier, non-écrasement, produits du socle inchangés) dans `tests/integration/test_eval_pipeline.py`
- [X] T020 [P] Écrire les tests `slow` sur les vraies données (effectifs cohérents avec le socle, SC-003, SC-006, SC-008) dans `tests/slow/test_real_eval.py`
- [X] T021 Produire et évaluer les deux références sur `data/raw`, mesurer la durée (SC-005), lancer `uv run pytest -m slow`, corriger ce qui échoue
- [X] T022 [P] Mettre à jour `CLAUDE.md` (commande `defects-eval`, format des scores et de la déclaration, emplacement des résultats)

---

## Dependencies & Execution Order

- **Setup (1)** puis **Foundational (2)** bloquent tout.
- **US1 (3)** d'abord ; **US2 (4)** s'appuie sur `evaluate` ; **US3 (5)** s'appuie sur la commande de US2 pour être évaluée ; **US4 (6)** complète le résultat de US1.
- **Polish (7)** en dernier.

### Parallel Opportunities

- T004 et T005 (mêmes fichier : à écrire ensemble) ; T012, T015, T016 entre elles.

## Implementation Strategy

MVP = phases 1 à 3 (mesure principale depuis Python). Puis refus et commande, références,
courbe et rapport, et enfin les vraies données.

## Notes

- Les paramètres de la référence `pixels` sont fixés avant de voir les résultats et ne sont pas
  ajustés ensuite.
- Aucun résultat n'entre dans git.
