# Tasks: Interface d'inspection des scans

**Input**: Design documents from `/specs/008-interface-inspection/`

**Tests**: inclus (serveur avec `pytest`, logique du site avec `vitest`, contrôle visuel).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T001 Ajouter `scipy` aux dépendances, le groupe `web` (`fastapi`, `uvicorn`, `httpx` pour les tests) et le script `defects-web` dans `pyproject.toml`
- [X] T002 [P] Créer le projet du site dans `web/` (`package.json`, `vite.config.ts`, `tsconfig.json`, `index.html`) avec React, OpenSeadragon, GSAP, polices IBM Plex embarquées, `vitest` ; exclure `web/node_modules` et `web/dist` de git

---

## Phase 2: Foundational (Blocking Prerequisites)

- [X] T003 Réécrire `find_zones` avec `scipy.ndimage` sans changer ses résultats (tests de 006 et 007 inchangés) dans `src/defect_detection/detect.py` (research.md R4)
- [X] T004 Ajouter à `response_map` un rappel appelé à chaque lot de tuiles dans `src/defect_detection/detect.py` (research.md R2)
- [X] T005 [P] Écrire la pyramide de niveaux et le découpage en morceaux, avec leurs tests, dans `src/defect_detection/pyramid.py` et `tests/unit/test_pyramid.py` (research.md R1 ; `data-model.md` `Pyramide`)
- [X] T006 Écrire l'état du serveur (scans, analyse en cours, résultats conservés, résultat pour un réglage), avec ses tests, dans `src/defect_detection/web_state.py` et `tests/unit/test_web_state.py` (`data-model.md` `Scan.status`, `Scan.seen_in_training`, `Analyse`, `Résultat pour un réglage`)
- [X] T007 Écrire l'API locale et la commande `defects-web`, avec leurs tests (zones identiques à `detect_scan`, erreurs, aucune écriture dans les données brutes), dans `src/defect_detection/web_server.py` et `tests/integration/test_web_server.py` (contracts/api.md)
- [X] T008 [P] Écrire les jetons de couleur, la typographie et la mise en page dans `web/src/styles/` (contracts/design.md)
- [X] T009 [P] Écrire les repères (scan, case, écran), l'état de l'application et les appels au serveur, avec leurs tests, dans `web/src/geometry.ts`, `web/src/state.ts`, `web/src/api.ts`

**Checkpoint**: le serveur répond et le site démarre

---

## Phase 3: User Story 1 - Voir un scan s'analyser sans rupture (Priority: P1) 🎯 MVP

- [X] T010 [US1] Afficher la liste des scans et la pièce avec OpenSeadragon dans `web/src/panels/ScanList.tsx` et `web/src/viewer/Viewer.tsx` ; passage continu de la vignette à la pièce
- [X] T011 [US1] Écrire la couche WebGL des réactions (carte de réponse en texture, seuil, estompage de ce qui n'est pas encore analysé, trait de balayage) dans `web/src/viewer/heatLayer.ts`
- [X] T012 [US1] Brancher le flux d'avancement : lots de tuiles écrits dans la texture, trait qui suit la dernière bande, repère du bas servant d'avancement, dans `web/src/App.tsx` et `web/src/panels/Strip.tsx`
- [X] T013 [US1] Animer le rassemblement des réactions en zones numérotées (cadres tracés, numéros dans l'ordre des rangs) dans `web/src/viewer/zoneLayer.ts`
- [X] T014 [US1] Rouvrir un scan déjà analysé sans calcul, avec le même rassemblement

**Checkpoint**: un scan s'analyse sous les yeux de l'inspecteur

---

## Phase 4: User Story 2 - Aller d'une zone à l'autre (Priority: P2)

- [X] T015 [US2] Écrire la liste des zones et la fiche d'une zone (rang, position, taille, score, masquage des marques) dans `web/src/panels/ZoneList.tsx`
- [X] T016 [US2] Écrire les déplacements continus de la caméra (recul, glissement, plongée), avec leurs tests, dans `web/src/viewer/flight.ts`
- [X] T017 [US2] Clavier (zone suivante, précédente, vue d'ensemble), lien de survol entre liste et pièce, curseur de position sur le repère du bas

**Checkpoint**: l'inspecteur parcourt les zones

---

## Phase 5: User Story 3 - Régler ce que l'on regarde (Priority: P3)

- [X] T018 [US3] Écrire le réglage de la part signalée : seuil appliqué dans la couche WebGL à chaque image, zones redemandées au serveur pendant le geste, dans `web/src/panels/Share.tsx`
- [X] T019 [US3] Animer la naissance, la croissance et la fusion des cadres entre deux réglages dans `web/src/viewer/zoneLayer.ts`

**Checkpoint**: le réglage se voit pendant le geste

---

## Phase 6: User Story 4 - Savoir ce que valent les résultats (Priority: P4)

- [X] T020 [US4] Afficher l'avertissement « panneau vu à l'apprentissage » et les mises en garde du résumé dans `web/src/panels/Notes.tsx`

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T021 États d'erreur (scan illisible, modèle absent, analyse interrompue), réduction des animations, navigation au clavier et repère de sélection
- [X] T022 Contrôle visuel dans le navigateur du parcours du quickstart ; corriger ce qui ne tient pas
- [X] T023 Vérifier qu'aucune requête ne sort du poste et que les données brutes sont inchangées
- [X] T024 [P] Mettre à jour `README.md`, `CLAUDE.md` et la CI (construction et tests du site)

## Dependencies & Execution Order

Setup → Foundational → US1 → US2 → US3 → US4 → Polish. Le serveur (T003 à T007) précède le site.
