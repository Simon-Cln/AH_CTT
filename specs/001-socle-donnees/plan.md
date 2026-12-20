# Implementation Plan: Socle de données pour la détection de défauts

**Branch**: `001-socle-donnees` | **Date**: 2026-12-20 | **Spec**: [spec.md](./spec.md)

## Summary

Produire, à partir des scans bruts et de leurs annotations, un catalogue (panneaux,
acquisitions, images), des annotations normalisées par acquisition, un index de tuiles avec
statut, un découpage en lots par panneau entier et un rapport de synthèse.

Approche : une commande `defects-data` avec une sous-commande par étape. Le rattachement des
images à une acquisition se fait par comparaison de contenu, car l'étude des données a montré
que des fichiers de même nom sont parfois des scans différents de la même pièce
([research.md](./research.md), R2). Les tuiles sont référencées par position et non recopiées.

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy`, `pillow`. Aucune dépendance d'apprentissage profond.

**Storage**: fichiers JSON et CSV dans `data/processed` ; découpages dans `splits/` (versionné)

**Testing**: `pytest` ; tests rapides sur images synthétiques, tests `slow` sur `data/raw`

**Target Platform**: macOS Apple Silicon, 24 Go de mémoire, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: préparation complète des données actuelles en moins de 30 minutes

**Constraints**: aucune écriture dans `data/raw` ; pic mémoire inférieur à 6 Go ; sorties
identiques d'une exécution à l'autre ; hors ligne

**Scale/Scope**: 75 fichiers bruts, environ 21 Go ; 10 panneaux ; de l'ordre de 25 acquisitions
et 25 000 tuiles ; 326 formes annotées dans 18 fichiers

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | `data/raw` ouvert en lecture seule ; refus de démarrer si un dossier de sortie s'y trouve ; test `slow` qui compare `data/raw` avant et après. |
| II. Découpage par panneau entier | Oui | Le lot est attribué au panneau ; acquisitions, images et tuiles en héritent. Fichier dans `splits/`, versionné, jamais écrasé. Test d'absence de fuite. |
| III. Métriques honnêtes | Oui | Statut `unverified` distinct de `healthy` ; nature rectangle / polygone conservée ; corrosion comptée à part par lot. Aucune métrique de modèle dans ce périmètre. |
| IV. Reproductibilité | Oui | Aucun aléa ; paramètres consignés dans `catalog.json` et le rapport ; `uv.lock`. |
| V. Simplicité | Oui, avec une exception justifiée | Deux dépendances, pas de base de données. Exception : décodage complet des `png` / `jpg`, voir Complexity Tracking. |

Re-vérification après conception (Phase 1) : inchangée, aucune nouvelle violation.

## Project Structure

### Documentation (this feature)

```text
specs/001-socle-donnees/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── cli.md
├── checklists/
│   └── requirements.md
└── tasks.md             # produit par /speckit-tasks
```

### Source Code (repository root)

```text
src/defect_detection/
├── __init__.py
├── pixels.py        # ouverture des images (projection mémoire ou décodage), lecture de fenêtres
├── orientation.py   # les 8 orientations : sur les tableaux et sur les points
├── matching.py      # versions réduites, score de contenu, regroupement en acquisitions
├── catalog.py       # recensement, panneaux, acquisitions, image de référence, fichiers écartés
├── annotations.py   # lecture X-AnyLabeling, jeu principal, passage au repère de référence
├── tiling.py        # grille de tuiles, statut, liens tuile – défaut
├── splits.py        # découpage en lots, identifiant, écriture sans écrasement
├── report.py        # rapport de synthèse
├── preview.py       # vignettes de contrôle visuel
├── io.py            # écriture JSON / CSV déterministe, garde-fou data/raw
└── cli.py           # commande defects-data

tests/
├── conftest.py              # fabrique de petits jeux de données synthétiques
├── unit/                    # un fichier par module
├── integration/
│   └── test_pipeline.py     # toutes les étapes sur un jeu synthétique
└── slow/
    └── test_real_data.py    # invariants sur data/raw (marqueur slow)

splits/                      # découpages versionnés
```

**Structure Decision**: un seul paquet `defect_detection`, un module par étape du pipeline,
conforme à la structure déjà en place (`src/defect_detection`, `tests`).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Principe V : chargement d'un scan entier pour les `png` et `jpg` | Ces formats ne se lisent pas par fenêtres ; 9 scans de la session `20251006` n'existent que sous cette forme | Les écarter ferait perdre 8 des 15 scans annotés ; une dépendance native de lecture en flux n'apporte rien quand le plus grand décodage pèse moins de 1 Go |
| Comparaison de contenu pour former les acquisitions | Les noms de fichiers ne disent pas quel scan est quel scan ([research.md](./research.md), R2) | Regrouper par nom placerait des annotations au mauvais endroit sur 4 panneaux au moins |
