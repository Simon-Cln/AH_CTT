# Data Model: Socle de données

Tous les produits sont dans `data/processed/`, sauf le découpage, écrit dans `splits/`.
Les chemins d'images sont relatifs à `data/raw`. Les coordonnées sont en pixels, origine en
haut à gauche, `x` vers la droite, `y` vers le bas, dans le repère de l'image de référence.

## Entités

### Panneau

| Champ | Type | Règle |
|---|---|---|
| `panel_id` | texte | Déduit du nom de fichier : préfixe `LETTRE[chiffre]_NUMÉRO` (`C_1`, `F_3`, `T1_1`). Unique. |
| `acquisitions` | liste d'identifiants | Au moins une. |

### Acquisition

| Champ | Type | Règle |
|---|---|---|
| `acquisition_id` | texte | `<panel_id>-<nn>`, numéroté selon l'ordre alphabétique du chemin de l'image de référence. Stable tant que les données brutes ne changent pas. |
| `panel_id` | texte | Panneau d'appartenance. |
| `reference` | chemin | Image de référence (R1 : `raw` > `bmp` > `tiff` > `png` > `jpg`, non-gamma d'abord). |
| `width`, `height` | entiers | Dimensions de l'image de référence. |
| `images` | liste d'Image | Toutes les images de même contenu, référence comprise. |
| `kind` | `scan` \| `calibration` | `calibration` si le nom contient `MeasuringTape` ; exclue des tuiles. |
| `flags` | liste | `reference_avec_perte`, `reference_gamma` dans `catalog.json` ; `annotation_incomplete_possible`, `non_annotee` dans `annotations.json`, par acquisition. |

### Image

| Champ | Type | Règle |
|---|---|---|
| `path` | chemin | Unique. |
| `format` | `raw` \| `bmp` \| `tiff` \| `png` \| `jpg` | |
| `width`, `height` | entiers | Dans le repère propre du fichier. |
| `lossless` | booléen | Faux pour `jpg`. |
| `gamma` | booléen | Vrai si le nom contient `gamma`. |
| `orientation` | une des 8 | Transformation qui amène cette image sur l'image de référence : `id`, `rot90cw`, `rot180`, `rot90ccw`, `flip_h`, `flip_v`, `transpose`, `antitranspose`. `id` pour la référence. |
| `match_score` | décimal | Score de contenu contre la référence (1,0 pour la référence). |

### Fichier écarté

| Champ | Type | Règle |
|---|---|---|
| `path` | chemin | |
| `reason` | texte | `illisible`, `tronque`, `nom_non_reconnu`, `image_annotee_absente`, `repere_a_verifier`, `format_non_gere`. |

### Défaut

| Champ | Type | Règle |
|---|---|---|
| `defect_id` | texte | `<acquisition_id>-d<nnn>`, dans l'ordre du fichier source. |
| `acquisition_id` | texte | |
| `label` | texte | Classe d'origine, non modifiée. |
| `shape_type` | `rectangle` \| `polygon` \| `linestrip` | Nature d'origine. |
| `points` | liste de `[x, y]` | Dans le repère de la référence, rognés aux limites de l'image. |
| `bbox` | `[x0, y0, x1, y1]` | Boîte englobante des points. |
| `source` | chemin | Fichier JSON d'origine. |
| `clipped` | booléen | Vrai si un point dépassait l'image. |

Un jeu principal par acquisition ; les autres fichiers d'annotation de la même acquisition sont
listés dans `secondary_sources` avec leur nombre de formes.

### Tuile

| Champ | Type | Règle |
|---|---|---|
| `tile_id` | texte | `<acquisition_id>-y<yyyyy>-x<xxxxx>`. |
| `acquisition_id`, `panel_id` | texte | |
| `x`, `y`, `size` | entiers | Fenêtre `[x, x+size) x [y, y+size)` entièrement dans l'image ; la dernière rangée et la dernière colonne sont recalées sur le bord. |
| `status` | texte | Voir ci-dessous. |
| `fg_fraction` | décimal | Part de pixels au-dessus du seuil de fond. |
| `n_defects`, `labels` | entier, texte | Nombre de défauts touchés et leurs classes ; le détail est dans le lien tuile – défaut. « Touché » = la boîte englobante du défaut recouvre la tuile. |

Règle de statut, dans cet ordre :

1. `defective` : la tuile touche au moins un défaut du jeu principal.
2. `out_of_part` : `fg_fraction` sous le seuil (5 % par défaut).
3. `unverified` : l'acquisition est `non_annotee` ou `annotation_incomplete_possible`.
4. `healthy` : sinon.

### Lien tuile – défaut

| Champ | Type | Règle |
|---|---|---|
| `tile_id`, `defect_id` | texte | |
| `label`, `shape_type` | texte | Recopiés pour faciliter les comptages. |
| `bbox_in_tile` | `[x0, y0, x1, y1]` | Boîte du défaut rognée à la tuile, en coordonnées de la tuile. |

### Découpage

| Champ | Type | Règle |
|---|---|---|
| `split_id` | texte | 12 premiers caractères du SHA-256 du contenu canonique (`folds`). |
| `n_folds` | entier | 5 par défaut ; refus si supérieur au nombre de panneaux. |
| `folds` | dictionnaire `panel_id` → numéro de lot | Chaque panneau exactement une fois. |
| `corrosion_per_fold` | liste | Nombre de défauts `corrosion` + `pit_corrosion` par lot. |
| `warnings` | liste | Lots sans corrosion. |

## Fichiers produits

| Fichier | Contenu |
|---|---|
| `data/processed/catalog.json` | Panneaux, acquisitions, images, fichiers écartés, paramètres. |
| `data/processed/annotations.json` | Défauts par acquisition, sources secondaires, fichiers écartés. |
| `data/processed/tiles.csv` | Une ligne par tuile. |
| `data/processed/tile_defects.csv` | Une ligne par lien tuile – défaut. |
| `data/processed/tiles.meta.json` | Paramètres du découpage en tuiles. |
| `data/processed/report.md` | Rapport de synthèse. |
| `data/processed/cache/` | Versions réduites des images (accélération uniquement, supprimable). |
| `splits/split-<split_id>.json` | Découpage ; versionné par git ; jamais écrasé. |
| `splits/current.json` | Identifiant du découpage en vigueur. |

## Invariants vérifiés automatiquement

- Tout fichier de `data/raw` est soit dans une acquisition, soit un fichier d'annotation lu,
  soit écarté avec une raison (SC-001).
- Aucun `panel_id` dans deux lots (SC-004).
- Somme des défauts par classe du rapport = nombre de défauts des jeux principaux (SC-003).
- Sorties identiques d'une exécution à l'autre : clés triées, ordre des lignes fixé, aucun
  horodatage dans les fichiers de données (SC-005).
