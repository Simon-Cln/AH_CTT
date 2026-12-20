# Data Model: Protocole d'évaluation

## Entrées

### Scores (`scores.csv`)

| Champ | Type | Règle |
|---|---|---|
| `tile_id` | texte | Identifiant d'une tuile de `tiles.csv`. Unique. Inconnu = refus. |
| `score` | décimal | Fini. Plus haut = plus suspect. Vide, non numérique, `nan` ou infini = refus. |

Couverture obligatoire : toutes les tuiles de statut `defective` et `healthy`. Les tuiles
`unverified` et `out_of_part` sont facultatives.

### Déclaration (`declaration.json`)

| Champ | Type | Règle |
|---|---|---|
| `split_id` | texte | Obligatoire. Doit être égal au découpage en vigueur (`splits/current.json`). |
| `method` | texte | Obligatoire, non vide, lettres, chiffres, `-`, `_`, `.` uniquement (sert de nom de dossier). |
| `params` | objet | Obligatoire (peut être vide). |
| `code_version` | texte | Obligatoire, non vide. |
| `seed` | entier | Obligatoire. |
| `cross_validated` | booléen | Obligatoire, doit valoir vrai : chaque tuile a été notée sans qu'aucune tuile de son panneau ait servi à régler le détecteur. |

## Paramètres du protocole

| Champ | Défaut | Règle |
|---|---|---|
| `fa_rates` | `[0.01, 0.05]` | Points de fonctionnement de la mesure principale ; chacun dans `]0, 1]`. |
| `curve_rates` | grille de research.md R4 | Fixe. |
| `min_defects` | `5` | Seuil de la mention « effectif faible ». |

## Résultat (`results.json`)

| Champ | Contenu |
|---|---|
| `declaration` | La déclaration, telle que remise. |
| `protocol` | Paramètres du protocole et rappel des conventions (comptage par acquisition, taux lu sur le lot évalué). |
| `split` | `split_id`, `n_folds`, panneaux par lot. |
| `folds` | Une entrée par lot, voir ci-dessous. |
| `classes` | Une entrée par groupe de classes, voir ci-dessous. |
| `main` | Mesure principale : pour chaque taux de `fa_rates`, total, moyenne et écart-type entre lots, effectifs. |

### Lot (`folds[k]`)

| Champ | Type | Règle |
|---|---|---|
| `fold` | entier | |
| `panels` | liste | Panneaux du lot. |
| `n_healthy`, `n_defective`, `n_unverified_scored` | entiers | Tuiles du lot ayant un score, par statut. |
| `evaluable` | booléen | Faux si `n_healthy` vaut 0. |
| `operating_points` | liste | Pour chaque taux de `fa_rates` et de `curve_rates` : `fa_rate`, `threshold` (ou `null` si aucun seuil ne convient), `fa_achieved`, `false_alarms`, `unverified_alarms`. |
| `auroc` | dictionnaire groupe → décimal ou `null` | `null` si le lot n'a aucune tuile du groupe. |

### Groupe de classes (`classes[g]`)

| Champ | Type | Règle |
|---|---|---|
| `group` | texte | `corrosion` (= `corrosion` + `pit_corrosion`) ou le nom d'une autre classe. |
| `n_defects`, `n_panels` | entiers | Effectifs sur l'ensemble des lots évaluables. |
| `low_count` | booléen | Vrai si `n_defects < min_defects` ou `n_panels < 2`. |
| `by_rate` | liste | Pour chaque taux : `found`, `recall` total, `mean` et `std` entre lots, `n_folds` utilisés. |
| `by_fold` | liste | Pour chaque lot et chaque taux : `n_defects`, `found`, `recall` (`null` sans défaut). |
| `by_panel` | liste | Pour chaque panneau et chaque taux de `fa_rates` : `n_defects`, `found`, `recall`. |

## Règles de calcul

- Seuil d'un lot à un taux donné : research.md R1.
- Défaut retrouvé : au moins une tuile liée (`tile_defects.csv`) de score `>= seuil`. Sans
  seuil, aucun défaut n'est retrouvé.
- `recall` = `found / n_defects`. `mean`, `std` : sur les lots évaluables ayant au moins un
  défaut du groupe ; `std` vaut `null` s'il y a moins de deux lots.
- Tous les décimaux sont arrondis à 6 chiffres dans le fichier ; aucun horodatage.

## Fichiers

| Fichier | Contenu |
|---|---|
| `data/processed/predictions/<méthode>/scores.csv` | Scores d'une référence. |
| `data/processed/predictions/<méthode>/declaration.json` | Sa déclaration. |
| `data/processed/evaluations/<méthode>-<split_id>/results.json` | Résultat. |
| `data/processed/evaluations/<méthode>-<split_id>/report.md` | Rapport lisible. |
