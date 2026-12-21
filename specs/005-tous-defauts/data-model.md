# Data Model: Tous les défauts

Écarts par rapport à 002, 003 et 004.

## Paramètres du protocole

| Champ | Défaut | Règle |
|---|---|---|
| `main_group` | `tous` | Groupe servant de mesure principale : `tous` ou un groupe présent dans `classes`. Inconnu = refus. |

## Résultat (`results.json`)

| Champ | Changement |
|---|---|
| `protocol.main_group` | Nouveau : groupe de la mesure principale. |
| `classes` | Une entrée de plus, `group: "tous"`, placée en premier : tous les défauts mesurables. `low_count` y suit la même règle. |
| `main` | Tiré du groupe `main_group` ; `n_excluded` compte les défauts écartés de ce groupe (tous types pour `tous`). |
| `localized.classes`, `localized.main` | Mêmes changements. |
| `scans[].found`, `localized.scans[].found` | Une clé de plus, `tous`. |
| `scans[].n_defects` | Une clé de plus, `tous`. |
| `excluded.n_defects` | Une clé de plus, `tous`. |

Invariant : pour chaque taux, `found` du groupe `tous` égale la somme des `found` des autres
groupes ; de même pour `n_defects`.
