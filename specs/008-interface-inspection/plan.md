# Implementation Plan: Interface d'inspection des scans

**Branch**: `008-interface-inspection` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

Un serveur local en Python expose le détecteur existant : liste des scans, morceaux d'image à
tous les niveaux de zoom, analyse dont l'avancement est diffusé en direct, zones recalculées à
la volée pour un réglage donné. Un site en React affiche la pièce avec OpenSeadragon, dessine
les réactions du détecteur dans une couche WebGL posée dessus, et enchaîne les états avec GSAP.
Une seule commande, `defects-web`, lance le tout sur `127.0.0.1`.

Choix arrêtés avec l'utilisateur le 2026-12-21 : React + OpenSeadragon + GSAP ; couleur d'accent
orange minium ; les quatre parcours de la spécification.

## Technical Context

**Language/Version**: Python 3.12 (serveur) ; TypeScript 5 et React 19 (site)

**Primary Dependencies**: serveur : `fastapi`, `uvicorn` (groupe `web`), `scipy` (regroupement
rapide des zones) ; site : `react`, `openseadragon`, `gsap`, polices IBM Plex auto-hébergées
(`@fontsource`), `vite` pour la construction

**Storage**: pyramides d'images et cartes de réponse dans `data/processed/web/` (hors git) ;
site construit dans `web/dist/` (hors git)

**Testing**: `pytest` pour le serveur (client de test, descripteur factice) ; `vitest` pour la
logique du site ; contrôle visuel dans le navigateur

**Target Platform**: macOS Apple Silicon, navigateur récent (WebGL 2), tout en local

**Project Type**: application web locale : serveur Python et site statique

**Performance Goals**: pièce visible en moins de 2 s ; 60 images par seconde en navigation ;
réglage répercuté en moins de 0,1 s ; analyse d'un scan en une minute environ

**Constraints**: aucune requête hors du poste ; aucune écriture dans `data/raw` ; mêmes zones
que la commande ; utilisable au clavier ; respect de la réduction des animations

**Scale/Scope**: 33 scans de 16 384 px sur 35 000 à 60 000 px ; carte de réponse d'environ
512 x 1 400 cases par scan

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Le serveur n'écoute que sur `127.0.0.1`, lit les scans, écrit seulement dans `data/processed/web`. Polices et bibliothèques embarquées : aucune requête sortante. Test dédié. |
| II. Découpage par panneau entier | Oui | Aucune mesure nouvelle ; l'avertissement « panneau vu à l'apprentissage » est affiché sans action. |
| III. Métriques honnêtes | Oui | Les mises en garde du résumé sont affichées ; le vocabulaire est « zone suspecte », jamais « défaut » ; aucun type de défaut. |
| IV. Reproductibilité | Oui | Le serveur appelle les mêmes fonctions que la commande ; un test compare ses zones à celles de `detect_scan`. |
| V. Simplicité | Oui, avec deux ajouts justifiés | Voir Complexity Tracking. |

Re-vérification après conception : inchangée.

## Project Structure

### Documentation (this feature)

```text
specs/008-interface-inspection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/api.md
├── contracts/design.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/defect_detection/
├── detect.py          # zones par scipy ; avancement de la carte de réponse
├── pyramid.py         # niveaux de zoom d'un scan, morceaux d'image
├── web_state.py       # scans, analyses en cours, résultats conservés
└── web_server.py      # API locale, diffusion de l'avancement, commande defects-web

web/
├── index.html
├── package.json, vite.config.ts, tsconfig.json
└── src/
    ├── main.tsx, App.tsx
    ├── api.ts                 # appels au serveur, flux d'avancement
    ├── state.ts               # état de l'application (réducteur)
    ├── geometry.ts            # repères scan / case / écran
    ├── viewer/Viewer.tsx      # OpenSeadragon, caméra
    ├── viewer/heatLayer.ts    # couche WebGL des réactions
    ├── viewer/zoneLayer.ts    # cadres des zones, animation
    ├── viewer/flight.ts       # déplacements continus de la caméra
    ├── panels/                # liste des scans, liste des zones, réglage, mises en garde, repère
    ├── motion.ts              # durées, courbes, réduction des animations
    └── styles/                # jetons, typographie, mise en page

tests/
├── unit/test_pyramid.py, test_web_state.py
└── integration/test_web_server.py
web/src/**/*.test.ts
```

**Structure Decision**: le serveur vit dans le paquet Python existant et réutilise `detect.py`.
Le site est un projet séparé dans `web/`, construit en fichiers statiques que le serveur sert.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Nouvelle dépendance `scipy` | Regrouper les zones en quelques millisecondes pour que le réglage se répercute pendant le geste | Le parcours en Python pur de 006 prend plus d'une seconde à 5 % de surface signalée ; mêmes résultats exigés et testés |
| Second langage et chaîne de construction (`web/`) | Un site avec zoom dans des images de 700 millions de pixels et animations continues | Des pages générées côté serveur ne permettent ni la couche WebGL ni la continuité demandée |
