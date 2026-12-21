# Implementation Plan: Une liste de zones lisible

**Branch**: `007-zones-lisibles` | **Date**: 2026-12-21 | **Spec**: [spec.md](./spec.md)

## Summary

`find_zones` regroupe les cases signalées dont l'écart, en cases, ne dépasse pas la distance de
regroupement (voisinage carré), puis écarte les zones de moins de `min_cells` cases. Le résumé
gagne quatre champs ; la carte n'encadre que les zones listées. Deux options à la commande.

## Technical Context

**Language/Version**: Python 3.12 (compatible 3.13)

**Primary Dependencies**: `numpy` ; aucune nouvelle

**Storage**: inchangé

**Testing**: `pytest`, descripteur factice ; test `slow` existant

**Target Platform**: macOS Apple Silicon, exécution locale

**Project Type**: bibliothèque Python avec interface en ligne de commande

**Performance Goals**: pas de ralentissement sensible (quelques milliers de cases signalées)

**Constraints**: réglages neutres identiques à 006 ; seuil et surface signalée inchangés

**Scale/Scope**: 6 300 cases signalées sur le scan de référence

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principe | Respect | Comment |
|---|---|---|
| I. Données sources immuables | Oui | Inchangé. |
| II. Découpage par panneau entier | Oui | Sans objet. |
| III. Métriques honnêtes | Oui | Rien n'est caché : cases écartées comptées dans le résumé et visibles sur la carte. |
| IV. Reproductibilité | Oui | Réglages consignés dans le résumé ; calcul sans aléa. |
| V. Simplicité | Oui | Un voisinage plus large dans le parcours existant, sans dépendance. |

## Project Structure

### Source Code (repository root)

```text
src/defect_detection/
├── detect.py        # regroupement, taille minimale, résumé
└── detect_cli.py    # options --merge-distance et --min-cells

tests/
└── unit/test_detect.py
```

**Structure Decision**: modification de deux modules existants.

## Décisions

- **Regroupement** : deux cases signalées sont dans la même zone si leurs indices diffèrent d'au
  plus `r` en ligne et en colonne, avec `r = max(1, distance // côté de case)` ; à distance
  nulle, on garde le voisinage par un côté de 006. Alternative écartée : fusionner les boîtes
  qui se touchent (peut englober de grandes surfaces non signalées).
- **Taille minimale** : comptée en cases signalées de la zone, après regroupement.
- **Résumé** : `merge_distance_px`, `min_cells`, `n_zones_dropped`, `dropped_cells` ; l'invariant
  est `cases listées + dropped_cells = flagged_cells`.
- **Contrat** : `--merge-distance` (défaut `128`, `>= 0`) et `--min-cells` (défaut `2`, `>= 1`) ;
  valeurs invalides : code 2.

## Complexity Tracking

Aucune violation à justifier.
