# Data Model: Outil de détection

## Modèle (`data/processed/models/<nom>/`)

| Fichier | Contenu |
|---|---|
| `model.npz` | `w` (un poids par dimension du descripteur) et `b` (biais). |
| `model.json` | Voir ci-dessous. |

| Champ de `model.json` | Type | Règle |
|---|---|---|
| `name` | texte | Nom du modèle. |
| `descriptor` | objet | `model`, `input_size`, `crops`. |
| `tile_size`, `overlap` | entiers | Découpage utilisé à l'apprentissage (1 024 et 256). |
| `training` | objet | `target`, `weighting`, `n_defects`, `n_panels`, `panels` (liste), `split_id`, réglages du classifieur. |
| `code_version` | texte | Version du code à l'apprentissage. |
| `cross_validation` | objet ou `null` | Rappel de la mesure en validation croisée du même réglage : méthode, défauts retrouvés par tuile et au bon endroit pour 5 %. |

## Résultat d'un scan (`data/processed/detections/<scan>/`)

| Fichier | Contenu |
|---|---|
| `carte.jpg` | Scan réduit, réponse en rouge, zones encadrées et numérotées par leur rang. |
| `zones.csv` | Une ligne par zone, dans l'ordre des rangs. |
| `resume.json` | Résumé. |

### `zones.csv`

| Champ | Type | Règle |
|---|---|---|
| `rank` | entier | 1 = zone la plus suspecte. |
| `x0`, `y0`, `x1`, `y1` | entiers | Boîte en pixels du scan, dans l'image. |
| `area_px` | entier | Surface des cases de la zone. |
| `n_cells` | entier | Nombre de cases. |
| `score` | décimal | Réponse maximale de la zone. |
| `mean_score` | décimal | Réponse moyenne de la zone. |

### `resume.json`

| Champ | Type | Règle |
|---|---|---|
| `scan` | texte | Nom du fichier. |
| `width`, `height` | entiers | Dimensions du scan. |
| `model` | objet | Recopie de `model.json`. |
| `share_requested`, `share_flagged` | décimaux | Part de la surface de la pièce demandée et signalée. |
| `threshold` | décimal ou `null` | Seuil de réponse ; `null` si rien n'est signalé. |
| `part_cells`, `flagged_cells`, `cell_px` | entiers | Cases sur la pièce, cases signalées, côté d'une case. |
| `n_zones` | entier | Nombre de zones. |
| `warnings` | liste | Dont : panneau déjà vu à l'apprentissage, pièce absente. |
| `reading` | liste | Rappels : zones suspectes et non défauts certifiés ; l'outil signale toujours quelque chose ; performance en validation croisée. |

Invariants : toute boîte est dans l'image ; aucune case signalée n'est hors pièce ;
`share_flagged <= share_requested`.
