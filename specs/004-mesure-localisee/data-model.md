# Data Model: Mesure localisée

Écarts par rapport à [002](../002-protocole-evaluation/data-model.md) et
[003](../003-seuil-par-scan/data-model.md).

## Entrée optionnelle : réactions (`points.csv`)

| Champ | Type | Règle |
|---|---|---|
| `tile_id` | texte | Tuile connue de `tiles.csv`. Inconnue = refus. Peut se répéter. |
| `x`, `y` | décimaux | Position dans la tuile, `0 <= valeur <= taille de la tuile`. Hors bornes = refus. |
| `score` | décimal | Fini. Plus haut = plus suspect. Invalide = refus. |

## Paramètres du protocole

| Champ | Défaut | Règle |
|---|---|---|
| `tolerance` | `32` | Pixels du scan ; décimal `>= 0`. Présent seulement si des réactions sont fournies. |

## Résultat (`results.json`)

### Nouveau : `localized`

`null` si aucune réaction n'est fournie. Sinon :

| Champ | Type | Règle |
|---|---|---|
| `tolerance` | décimal | Tolérance utilisée. |
| `n_points` | entier | Réactions retenues (tuiles saines ou avec défaut de scans mesurables). |
| `n_ignored` | entier | Réactions ignorées (tuiles non vérifiées, hors pièce, scans non mesurables). |
| `scans` | liste | Par scan mesurable : `acquisition_id`, `operating_points` (`fa_rate`, `threshold`, `false_alarms`, `fa_achieved`), `found` par groupe aux taux de `fa_rates`. |
| `classes` | liste | Même forme que `classes` : `group`, `n_defects`, `n_panels`, `by_rate`, `by_fold`, `by_panel`. |
| `main` | liste | Même forme que `main`, pour la corrosion. |

Invariants : `localized.classes[g].n_defects` égale `classes[g].n_defects` ; les scans de
`localized.scans` sont exactement les scans mesurables.

## Règles de calcul

- Score localisé d'une tuile : maximum des scores de ses réactions ; `-inf` sans réaction.
- Seuil localisé d'un scan : règle de 002 R1 sur les scores localisés de ses tuiles saines.
- Défaut retrouvé : research.md R3.

## Fichiers

| Fichier | Contenu |
|---|---|
| `data/processed/predictions/<méthode>/points.csv` | Réactions d'un détecteur (optionnel). |
