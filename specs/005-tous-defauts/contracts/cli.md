# Contrat : évolution de `defects-eval run`

## Nouvelle option

| Option | Défaut | Rôle |
|---|---|---|
| `--main-group` | `tous` | Groupe de la mesure principale. `corrosion` redonne la mesure d'avant ce changement. Un groupe absent des données est refusé (code 2). |

## Ligne de résumé

« défauts retrouvés » (ou « corrosion retrouvée » avec `--main-group corrosion`), suivie des
taux exprimés en « tuiles sans annotation signalées », puis du nombre de défauts écartés.

## Compatibilité

Les fichiers d'entrée sont inchangés. Un résultat produit avant ce changement diffère du
nouveau : le remplacer demande `--force`.

## Interface Python

`evaluate(..., main_group="tous")`.
