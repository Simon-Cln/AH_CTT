# Tasks: Socle de données pour la détection de défauts

**Input**: Design documents from `/specs/001-socle-donnees/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/cli.md, quickstart.md

**Tests**: inclus. Le plan et le quickstart exigent des tests rapides sur images synthétiques et
des tests `slow` sur les vraies données.

**Organization**: tâches regroupées par user story, chacune livrable et testable seule.

## Format: `[ID] [P?] [Story] Description`

- **[P]** : parallélisable (fichiers différents, aucune dépendance sur une tâche en cours)
- **[Story]** : user story concernée (US1 à US4)

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: dépendances, point d'entrée, structure des tests

- [X] T001 Ajouter `numpy` et `pillow` aux dépendances et déclarer le script `defects-data = "defect_detection.cli:main"` dans `pyproject.toml`, puis `uv sync`
- [X] T002 [P] Créer `tests/unit/`, `tests/integration/`, `tests/slow/` et `splits/.gitkeep` ; déplacer `tests/test_package.py` dans `tests/unit/test_package.py`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: briques communes à toutes les étapes

**⚠️ CRITICAL**: aucune user story ne peut commencer avant la fin de cette phase

- [X] T003 [P] Écrire les 8 orientations sur tableaux et sur points (avec dimensions d'arrivée) dans `src/defect_detection/orientation.py`, selon `data-model.md` `Image.orientation`
- [X] T004 [P] Écrire les tests des orientations (tableau et points cohérents entre eux, aller-retour) dans `tests/unit/test_orientation.py`
- [X] T005 [P] Écrire `open_pixels` et `read_window` dans `src/defect_detection/pixels.py` : projection mémoire pour `raw` (largeur 16 384) et `bmp` 8 bits (lignes de bas en haut), décodage Pillow en niveaux de gris pour `png` / `jpg` / `tiff`, erreurs explicites pour fichier illisible ou tronqué (research.md R1)
- [X] T006 [P] Écrire les tests de lecture des formats (même contenu lu depuis `raw`, `bmp`, `png`, `tiff` ; fichier tronqué refusé) dans `tests/unit/test_pixels.py`
- [X] T007 [P] Écrire l'écriture déterministe JSON / CSV et le garde-fou « aucune sortie sous `data/raw` » dans `src/defect_detection/io.py` (contracts/cli.md, Garanties)
- [X] T008 [P] Écrire les tests de `io.py` (clés triées, sorties identiques, refus d'un dossier de sortie situé dans les données brutes) dans `tests/unit/test_io.py`
- [X] T009 Écrire la fabrique de jeux de données synthétiques dans `tests/conftest.py` : petits scans texturés en plusieurs formats, une variante tournée et gamma, deux acquisitions distinctes d'un même panneau, une image de calibration, annotations X-AnyLabeling, un fichier tronqué
- [X] T010 Écrire le squelette de la commande (`argparse`, options communes, codes de sortie, vérification des prérequis d'étape) dans `src/defect_detection/cli.py` (contracts/cli.md)

**Checkpoint**: fondations prêtes

---

## Phase 3: User Story 1 - Savoir exactement quelles données existent (Priority: P1) 🎯 MVP

**Goal**: catalogue des panneaux, acquisitions et images, et annotations normalisées par acquisition

**Independent Test**: `uv run defects-data catalog` puis `annotations` sur `data/raw`, et contrôle visuel de trois acquisitions avec `preview`

### Tests for User Story 1

- [X] T011 [P] [US1] Tests du score de contenu et du regroupement (même scan en plusieurs formats réunis ; variante tournée et gamma rattachée avec la bonne orientation ; deux scans du même panneau séparés ; cas intermédiaire séparé) dans `tests/unit/test_matching.py`
- [X] T012 [P] [US1] Tests du catalogue (identifiant de panneau, choix de la référence, drapeaux, image de calibration, fichiers écartés, exhaustivité) dans `tests/unit/test_catalog.py`
- [X] T013 [P] [US1] Tests des annotations (jeu principal, sources secondaires, drapeau d'incomplétude, passage au repère de référence, rognage, image annotée absente) dans `tests/unit/test_annotations.py`

### Implementation for User Story 1

- [X] T014 [US1] Écrire les versions réduites avec cache, le score de contenu en « portrait » et le regroupement en acquisitions dans `src/defect_detection/matching.py` (research.md R2 ; `data-model.md` `Image.match_score`, `Image.orientation`)
- [X] T015 [US1] Écrire le recensement, les panneaux, les acquisitions, le choix de la référence et les fichiers écartés dans `src/defect_detection/catalog.py` (`data-model.md` `Panneau.panel_id`, `Acquisition.acquisition_id`, `Acquisition.reference`, `Acquisition.kind`, `Acquisition.flags`, `Image.format`, `Image.lossless`, `Image.gamma`, `Fichier écarté.reason`)
- [X] T016 [US1] Écrire la lecture X-AnyLabeling, le choix du jeu principal et la transformation des points dans `src/defect_detection/annotations.py` (research.md R3 ; `data-model.md` `Défaut.defect_id`, `Défaut.shape_type`, `Défaut.points`, `Défaut.bbox`, `Défaut.clipped`)
- [X] T017 [US1] Brancher les sous-commandes `catalog` et `annotations` dans `src/defect_detection/cli.py`
- [X] T018 [US1] Écrire les vignettes de contrôle visuel et la sous-commande `preview` dans `src/defect_detection/preview.py` et `src/defect_detection/cli.py`

**Checkpoint**: catalogue et annotations utilisables seuls

---

## Phase 4: User Story 2 - Disposer de tuiles exploitables (Priority: P2)

**Goal**: index de tuiles avec panneau, acquisition, position, statut et défauts touchés

**Independent Test**: `uv run defects-data tiles`, puis vérifier sur une acquisition annotée que les tuiles couvrent l'image et que chaque défaut est rattaché à au moins une tuile

### Tests for User Story 2

- [X] T019 [P] [US2] Tests de la grille (couverture complète, recalage au bord, recouvrement), des liens tuile – défaut (défaut à cheval, boîte rognée) et de la règle de statut dans son ordre dans `tests/unit/test_tiling.py`

### Implementation for User Story 2

- [X] T020 [US2] Écrire la grille, la part de pixels de la pièce, le statut et les liens dans `src/defect_detection/tiling.py` (research.md R4 et R5 ; `data-model.md` `Tuile.tile_id`, `Tuile.status`, `Tuile.fg_fraction`, `Lien tuile – défaut.bbox_in_tile`)
- [X] T021 [US2] Brancher la sous-commande `tiles` (écrit `tiles.csv` et `tile_defects.csv`, exclut les acquisitions `calibration`) dans `src/defect_detection/cli.py`

**Checkpoint**: tuiles disponibles

---

## Phase 5: User Story 3 - Disposer d'un découpage fiable pour évaluer (Priority: P3)

**Goal**: découpage en lots par panneau entier, déterministe, identifié, versionné

**Independent Test**: `uv run defects-data split` deux fois de suite : même fichier ; aucun panneau dans deux lots

### Tests for User Story 3

- [X] T022 [P] [US3] Tests du découpage (un panneau, un lot ; déterminisme ; équilibre de la corrosion ; avertissement de lot sans corrosion ; refus si trop de lots ; pas d'écrasement, nouvel identifiant si le contenu change) dans `tests/unit/test_splits.py`

### Implementation for User Story 3

- [X] T023 [US3] Écrire l'affectation gloutonne, l'identifiant et l'écriture sans écrasement dans `src/defect_detection/splits.py` (research.md R6 ; `data-model.md` `Découpage.split_id`, `Découpage.n_folds`, `Découpage.folds`, `Découpage.warnings`)
- [X] T024 [US3] Brancher la sous-commande `split` (écrit `splits/split-<id>.json` et `splits/current.json`) dans `src/defect_detection/cli.py`

**Checkpoint**: découpage disponible

---

## Phase 6: User Story 4 - Lire un état des lieux chiffré (Priority: P4)

**Goal**: rapport de synthèse lisible

**Independent Test**: comparer les totaux par classe du rapport au comptage des jeux principaux

### Tests for User Story 4

- [X] T025 [P] [US4] Tests du rapport (totaux cohérents entre classe, panneau et lot ; fichiers écartés et signalements présents ; paramètres rappelés) dans `tests/unit/test_report.py`

### Implementation for User Story 4

- [X] T026 [US4] Écrire le rapport dans `src/defect_detection/report.py` (spec.md FR-019)
- [X] T027 [US4] Brancher les sous-commandes `report` et `all` dans `src/defect_detection/cli.py`

**Checkpoint**: toutes les étapes fonctionnent

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T028 Écrire le test de bout en bout sur jeu synthétique (toutes les étapes, deux exécutions identiques, données brutes inchangées, codes de sortie du contrat) dans `tests/integration/test_pipeline.py`
- [X] T029 [P] Écrire les tests `slow` sur `data/raw` (SC-001, SC-003, SC-004, SC-005, SC-007) dans `tests/slow/test_real_data.py`
- [X] T030 Lancer `uv run defects-data all` sur `data/raw`, mesurer la durée (SC-006), lancer `uv run pytest -m slow`, corriger ce qui échoue
- [X] T031 Faire le contrôle visuel de trois acquisitions avec `preview` (SC-002), dont une annotée sur une variante tournée, et ajuster les seuils de rattachement si nécessaire dans `src/defect_detection/matching.py`
- [X] T032 [P] Mettre à jour `CLAUDE.md` (entité acquisition, commandes `defects-data`, emplacement des découpages) et retirer les affirmations démenties par research.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** : aucune dépendance
- **Foundational (2)** : après Setup ; bloque toutes les user stories
- **US1 (3)** : après Foundational
- **US2 (4)** et **US3 (5)** : après US1 (elles lisent le catalogue et les annotations) ; indépendantes l'une de l'autre
- **US4 (6)** : après US2 et US3
- **Polish (7)** : après toutes les user stories

### Within Each User Story

- Tests écrits avant l'implémentation et en échec au départ
- Module avant branchement dans `cli.py`

### Parallel Opportunities

- T003 à T008 entre elles (fichiers distincts)
- T011, T012, T013 entre elles
- US2 et US3 une fois US1 terminée, à l'exception de leurs branchements dans `cli.py` (T021, T024), qui touchent le même fichier

## Parallel Example: User Story 1

```text
T011 tests/unit/test_matching.py
T012 tests/unit/test_catalog.py
T013 tests/unit/test_annotations.py
```

## Implementation Strategy

### MVP First (User Story 1 Only)

Phases 1 à 3, puis contrôle visuel : on sait alors combien de panneaux, d'acquisitions et de
défauts existent réellement.

### Incremental Delivery

US1 → US2 → US3 → US4, chacune validée par ses tests avant la suivante, puis la phase 7 sur les
vraies données.

## Notes

- Un commit par phase au minimum.
- Les tests rapides ne lisent jamais `data/`.
- Toute tâche qui touche `data/raw` autrement qu'en lecture est une erreur.
