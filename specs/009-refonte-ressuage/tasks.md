# Tâches : refonte du site autour du ressuage

- [X] T001 Étudier cinq sites primés dans le navigateur et consigner les règles dans `specs/009-refonte-ressuage/research.md`
- [X] T002 Remplacer les polices embarquées dans `web/package.json` et `web/src/main.tsx`
- [X] T003 [P] Ajouter `Pyramid.crop` dans `src/defect_detection/pyramid.py` et son test dans `tests/unit/test_pyramid.py`
- [X] T004 Ajouter la route `crop.jpg` dans `src/defect_detection/web_server.py` et son test dans `tests/integration/test_web_server.py`
- [X] T005 [US2] Réécrire le programme graphique des taches et du révélateur dans `web/src/viewer/heatLayer.ts`
- [X] T006 [P] [US3] Écrire la lampe rasante dans `web/src/viewer/lampLayer.ts`
- [X] T007 [P] [US3] Tracer les zones au crayon gras dans `web/src/viewer/zoneLayer.ts`
- [X] T008 [US3] Brancher lampe, canevas relu et point sous le curseur dans `web/src/viewer/Viewer.tsx`
- [X] T009 [P] [US1] Refaire l'accueil (compteur, titre, panneaux) dans `web/src/panels/ScanSheet.tsx`
- [X] T010 [P] [US3] Planche contact des zones dans `web/src/panels/Side.tsx` et `cropUrl` dans `web/src/api.ts`
- [X] T011 [P] [US3] Outils du contrôleur dans `web/src/panels/Controls.tsx`
- [X] T012 [P] [US2] Tracé de la réponse dans `web/src/panels/Ruler.tsx`, `columnPeaks` dans `web/src/geometry.ts` et son test
- [X] T013 Orchestration (révélateur, lampe, ronde, coordonnées) dans `web/src/App.tsx`
- [X] T014 Identité complète dans `web/src/styles/site.css`
- [X] T015 Vérifier dans le navigateur : accueil, ouverture, contrôle en direct, taches, lampe, planche contact
- [X] T016 Mettre à jour `README.md`, `CLAUDE.md` et `specs/008-interface-inspection/contracts/api.md`

## Deuxième passe (demande du 2026-12-21 : en-tête, pied de page, comparaison avec les annotations, autres idées)

- [X] T017 Étudier l'en-tête et le pied de page de sites primés, consigner dans `specs/009-refonte-ressuage/research.md`
- [X] T018 Servir les annotations d'un scan dans le repère d'affichage, sans le type : `src/defect_detection/web_state.py`, `web_server.py`, tests
- [X] T019 [US4] Marques de l'annotateur à la craie, superposées ou en rideau, dans `web/src/viewer/zoneLayer.ts`, `heatLayer.ts`, `web/src/App.tsx`
- [X] T020 [US4] Compte des annotations recoupées par une zone : `matchedShapes` dans `web/src/geometry.ts`, affichage dans `web/src/panels/Controls.tsx`
- [X] T021 [P] Pied à coulisse dans `web/src/viewer/zoneLayer.ts` et `Viewer.tsx`
- [X] T022 [P] Relecture du balayage en tirant sur la règle : `web/src/panels/Ruler.tsx`, `web/src/App.tsx`
- [X] T023 [P] Crépitement pendant le contrôle : `web/src/sound.ts`
- [X] T024 [P] Ronde par le plus proche voisin, chemin tracé : `tourOrder` dans `web/src/geometry.ts`
- [X] T025 En-tête fixe et pied de page plein écran : `web/src/panels/ScanSheet.tsx`, `web/src/styles/site.css`
- [X] T026 Vérifier dans le navigateur : en-tête, pied de page, comparaison superposée et en rideau, pied à coulisse, ronde. Non vérifié à l'écran : relecture du balayage, crépitement (son), mode « réduire les animations ».
