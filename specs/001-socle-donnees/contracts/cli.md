# Contrat : interface en ligne de commande

Commande : `uv run defects-data <étape> [options]`

## Étapes

| Étape | Lit | Écrit | Dépend de |
|---|---|---|---|
| `catalog` | `data/raw` | `catalog.json`, `cache/` | — |
| `annotations` | `catalog.json`, JSON de `data/raw` | `annotations.json` | `catalog` |
| `tiles` | `catalog.json`, `annotations.json`, images de référence | `tiles.csv`, `tile_defects.csv` | `annotations` |
| `split` | `catalog.json`, `annotations.json` | `splits/split-<id>.json`, `splits/current.json` | `annotations` |
| `report` | tout ce qui précède | `report.md` | `tiles`, `split` |
| `all` | — | tout | — |
| `preview` | `catalog.json`, `annotations.json`, image de référence | vignettes PNG des défauts avec leur contour, dans `--out` | `annotations` |

`preview` prend `--acquisition <id>` (obligatoire), `--out <dossier>` (défaut
`data/processed/preview`) et `--max <n>` (défaut `12`). Elle n'est pas lancée par `all`.

## Options communes

| Option | Défaut | Rôle |
|---|---|---|
| `--raw-dir` | `data/raw` | Données brutes (lecture seule). |
| `--out-dir` | `data/processed` | Produits. |
| `--splits-dir` | `splits` | Découpages versionnés. |

## Options par étape

| Étape | Option | Défaut |
|---|---|---|
| `catalog` | `--match-threshold` | `0.90` |
| `catalog` | `--match-margin` | `0.05` |
| `tiles` | `--tile-size` | `1024` |
| `tiles` | `--overlap` | `256` |
| `tiles` | `--bg-level` | `16` |
| `tiles` | `--min-fg-fraction` | `0.05` |
| `split` | `--folds` | `5` |

## Codes de sortie

| Code | Sens |
|---|---|
| `0` | Succès (des fichiers écartés ou des signalements ne sont pas des échecs). |
| `1` | Erreur d'exécution inattendue. |
| `2` | Mauvais usage : option invalide, étape préalable manquante, `--out-dir` situé dans `--raw-dir`, nombre de lots supérieur au nombre de panneaux. |

## Garanties

- Aucune écriture sous `--raw-dir` ; la commande refuse de démarrer si `--out-dir` ou
  `--splits-dir` s'y trouve.
- Sortie standard : une ligne de résumé par étape (compteurs). Erreurs sur la sortie d'erreur.
- Une étape dont le prérequis manque s'arrête avec le code `2` et nomme l'étape à lancer.
- `split` n'écrase jamais un découpage existant : même contenu, même fichier ; contenu
  différent, nouveau fichier.

## Interface Python (pour les expériences à venir)

`defect_detection.pixels.open_pixels(path) -> tableau 2D uint8` : donne accès aux pixels d'une
image de référence, par projection mémoire quand le format le permet.

`defect_detection.pixels.read_window(pixels, x, y, size) -> tableau (size, size) uint8` : lit
une tuile à partir d'une ligne de `tiles.csv`.
