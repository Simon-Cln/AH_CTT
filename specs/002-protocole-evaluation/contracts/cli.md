# Contrat : commande `defects-eval`

Commande : `uv run defects-eval <sous-commande> [options]`

## Sous-commandes

| Sous-commande | Lit | Écrit |
|---|---|---|
| `baseline` | `tiles.csv`, `catalog.json`, images de référence (méthode `pixels`), découpage en vigueur | `predictions/<méthode>/scores.csv` et `declaration.json` |
| `run` | scores, déclaration, `tiles.csv`, `tile_defects.csv`, découpage en vigueur | `evaluations/<méthode>-<split_id>/results.json` et `report.md` |

## Options communes

| Option | Défaut |
|---|---|
| `--raw-dir` | `data/raw` |
| `--out-dir` | `data/processed` |
| `--splits-dir` | `splits` |

## Options de `baseline`

| Option | Défaut | Rôle |
|---|---|---|
| `--method` | obligatoire | `random` ou `pixels` |
| `--seed` | `0` | Graine (utilisée par `random`, déclarée par les deux) |

## Options de `run`

| Option | Défaut | Rôle |
|---|---|---|
| `--scores` | obligatoire | Fichier CSV des scores |
| `--declaration` | obligatoire | Fichier JSON de déclaration |
| `--fa-rates` | `0.01 0.05` | Taux de fausses alarmes de la mesure principale |
| `--force` | absent | Remplace un résultat existant et différent |

## Codes de sortie

| Code | Sens |
|---|---|
| `0` | Résultat produit (ou déjà présent et identique). |
| `1` | Erreur d'exécution inattendue. |
| `2` | Refus : déclaration ou scores invalides, prérequis manquant, résultat existant et différent sans `--force`, dossier de sortie dans les données brutes. |

## Garanties

- En cas de refus, aucun fichier n'est créé ni modifié ; le motif est écrit sur la sortie
  d'erreur et désigne le champ, la tuile ou le découpage en cause.
- Les produits du socle (`catalog.json`, `annotations.json`, `tiles.csv`, `tile_defects.csv`,
  `splits/`) ne sont jamais modifiés.
- Sortie standard : une ligne de résumé (méthode, découpage, mesure principale à chaque taux).

## Interface Python

`defect_detection.evaluation.evaluate(tiles, links, split, scores, declaration, fa_rates)`
renvoie le résultat sous forme de dictionnaire (voir data-model.md), sans rien écrire. C'est le
point d'entrée pour évaluer un détecteur depuis une expérience.
