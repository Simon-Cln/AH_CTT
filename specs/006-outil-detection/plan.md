# Implementation Plan: Outil de détection de défauts sur un scan

**Branch**: `006-outil-detection` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

Une commande `defects-detect scan <fichier>` découpe le scan en tuiles, les décrit avec le
modèle DINOv2 gelé, applique le classifieur linéaire du modèle final, assemble une carte de
réponse à la résolution des cases, signale la part de surface demandée, regroupe les cases
voisines en zones et écrit une carte, une liste et un résumé. Le modèle final est produit par
le script d'expérience déjà mesuré, appris cette fois sur tous les lots.

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy`, `pillow` pour la logique et les sorties ; `torch` et `timm`
(groupe `ml`, déjà présent) pour décrire les tuiles, chargés seulement à l'exécution

**Storage**: modèle dans `data/processed/models/<nom>/` ; résultats dans
`data/processed/detections/<scan>/` ; rien dans git

**Testing**: `pytest` ; tests rapides avec un descripteur factice (sans `torch`) ; test `slow`
sur un vrai scan

**Target Platform**: macOS Apple Silicon, 24 Go de mémoire, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: un scan traité en moins de 5 minutes

**Constraints**: aucune écriture dans `data/raw` ; sorties identiques d'une exécution à
l'autre ; lecture du scan par bandes

**Scale/Scope**: un scan = environ 1 300 tuiles, soit 1,3 million de cases de 32 px

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Lecture seule ; refus si le dossier de sortie est dans les données brutes ; test dédié. Le scan n'est envoyé à aucun service. |
| II. Découpage par panneau entier | Oui | L'outil ne mesure rien ; il prévient quand le scan vient d'un panneau d'apprentissage. La performance citée est celle de la validation croisée. |
| III. Métriques honnêtes | Oui | Aucune métrique nouvelle. Le résumé dit que les zones sont suspectes, non certifiées, et que l'outil signale toujours quelque chose. |
| IV. Reproductibilité | Oui | Le modèle enregistre réglages, version du code, effectifs ; le résumé recopie ces éléments et le réglage. Calcul sans aléa. |
| V. Simplicité | Oui | Réutilise le classifieur retenu par les expériences, la lecture par bandes et les garde-fous existants ; composantes connexes écrites sans dépendance. |

Re-vérification après conception : inchangée.

## Project Structure

### Documentation (this feature)

```text
specs/006-outil-detection/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/cli.md
├── checklists/requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/defect_detection/
├── describe.py      # descripteur DINOv2 (torch et timm chargés à l'usage)
├── detect.py        # carte de réponse, seuil par part de surface, zones, rendu, écriture
└── detect_cli.py    # commande defects-detect

experiments/
├── common.py        # réutilise describe.py
└── probe_dino.py    # option --final : modèle appris sur tous les lots

tests/
├── unit/test_detect.py
└── slow/test_real_detect.py
```

**Structure Decision**: trois nouveaux modules dans le paquet existant ; l'apprentissage reste
dans le script d'expérience qui a été mesuré, pour ne pas dupliquer la recette.

## Complexity Tracking

Aucune violation à justifier.
