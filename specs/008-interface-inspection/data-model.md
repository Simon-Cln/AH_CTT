# Data Model: Interface d'inspection

## Côté serveur

### Scan (lu dans `catalog.json`)

| Champ | Type | Règle |
|---|---|---|
| `id` | texte | Identifiant d'acquisition (`C_6-02`). |
| `panel_id` | texte | |
| `name` | texte | Nom du fichier de référence. |
| `width`, `height` | entiers | |
| `status` | `nouveau` \| `en_cours` \| `analyse` | Selon qu'une analyse existe ou tourne. |
| `seen_in_training` | booléen | Le panneau a servi à l'apprentissage du modèle. |

### Pyramide (`data/processed/web/pyramid/<id>/`)

Niveau `k` : le scan réduit d'un facteur `2^k`, en `uint8`, un fichier par niveau, jusqu'à ce
que le petit côté passe sous 512 px. Les morceaux font 512 px et sont servis en JPEG.

### Analyse (`data/processed/web/analyses/<id>/`)

| Fichier | Contenu |
|---|---|
| `heat.npy` | Carte de réponse (`float32`, `-inf` hors pièce). |
| `meta.json` | `cell_px`, dimensions de la carte, `part_cells`, modèle utilisé, avertissements, mises en garde. |

### Événements d'analyse (flux)

| Événement | Contenu |
|---|---|
| `start` | Dimensions de la carte, côté de case, nombre de tuiles à traiter. |
| `batch` | Tuiles traitées : position en cases, côté en cases, valeurs. Avancement en tuiles. |
| `done` | Carte complète disponible. |
| `error` | Message. |

### Résultat pour un réglage

`share_requested`, `share_flagged`, `threshold`, `flagged_cells`, `part_cells`, `n_zones`,
`n_zones_dropped`, `dropped_cells`, et `zones` (mêmes champs que `zones.csv` de 006).

## Côté site

| État | Champs |
|---|---|
| `scans` | Liste des scans. |
| `phase` | `accueil`, `ouverture`, `analyse`, `rassemblement`, `exploration`. |
| `heat` | Dimensions, côté de case, valeurs. |
| `progress` | Tuiles traitées, total, dernière bande traitée. |
| `result` | Résultat pour le réglage courant. |
| `selection` | Rang de la zone choisie, ou aucun. |
| `share` | Réglage courant. |

Transitions de phase : `accueil → ouverture → analyse → rassemblement → exploration` ; un scan
déjà analysé passe de `ouverture` à `rassemblement` directement.
