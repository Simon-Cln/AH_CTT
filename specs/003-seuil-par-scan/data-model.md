# Data Model: Seuil d'évaluation par scan

Écarts par rapport à [002](../002-protocole-evaluation/data-model.md). Tout ce qui n'est pas
cité ici est inchangé.

## Paramètres du protocole

| Champ | Défaut | Règle |
|---|---|---|
| `min_healthy` | `100` | Nombre minimal de tuiles saines pour qu'un scan soit mesurable ; entier `>= 1`. |

## Résultat (`results.json`)

### Nouveau : `scans`

Une entrée par scan ayant au moins une tuile avec score.

| Champ | Type | Règle |
|---|---|---|
| `acquisition_id` | texte | |
| `panel_id`, `fold` | texte, entier | |
| `n_healthy`, `n_defective` | entiers | Tuiles du scan ayant un score. |
| `measurable` | booléen | Vrai si `n_healthy >= min_healthy`. |
| `n_defects` | dictionnaire groupe → entier | Défauts annotés sur le scan, par groupe de classes. |
| `operating_points` | liste | Pour chaque taux : `fa_rate`, `threshold`, `false_alarms`, `fa_achieved`. Vide si non mesurable. |
| `auroc` | dictionnaire groupe → décimal ou `null` | `null` si non mesurable ou sans tuile du groupe. |

### Nouveau : `excluded`

| Champ | Type | Règle |
|---|---|---|
| `n_defects` | dictionnaire groupe → entier | Défauts des scans non mesurables, par groupe. |
| `scans` | liste | Pour chaque scan non mesurable portant des défauts : `acquisition_id`, `n_healthy`, `n_defects` (total). |

### Modifié : `folds[k]`

| Champ | Changement |
|---|---|
| `n_healthy`, `n_defective` | Somme sur les scans mesurables du lot. |
| `evaluable` | Vrai si le lot a au moins un scan mesurable. |
| `operating_points` | `false_alarms` et `fa_achieved` agrégés sur les scans mesurables ; `threshold` et `unverified_alarms` supprimés. |
| `auroc` | Moyenne des scans mesurables ayant une tuile du groupe. |
| `scans` | Nouveau : identifiants des scans mesurables du lot. |
| `n_unverified_scored` | Inchangé (information seulement). |

### Modifié : `classes[g]` et `main`

`n_defects`, `found`, `recall`, `by_fold`, `by_panel` ne portent que sur les scans mesurables.
`main` gagne `n_excluded` : défauts de corrosion écartés.

## Règles de calcul

- Seuil d'un scan : règle de 002 R1 sur les tuiles saines du scan.
- Défaut retrouvé : au moins une tuile liée de score `>` seuil de son scan.
- Scan d'un défaut : celui des tuiles qui le touchent (un défaut appartient à un seul scan).
