# Contrat : évolution de `defects-eval run`

Écarts par rapport à [002](../../002-protocole-evaluation/contracts/cli.md).

## Nouvelle option

| Option | Défaut | Rôle |
|---|---|---|
| `--min-healthy` | `100` | Nombre minimal de tuiles saines pour qu'un scan soit mesurable. Une valeur inférieure à 1 est refusée (code 2). |

## Ligne de résumé

La ligne affichée donne, après la mesure principale, le nombre de défauts de corrosion écartés
parce que leur scan n'est pas mesurable.

## Compatibilité

- Les fichiers d'entrée (scores, déclaration) sont inchangés.
- `tiles.csv` doit porter `acquisition_id` (c'est le cas depuis le socle 001).
- Un résultat produit avec le protocole 002 diffère du nouveau : le remplacer demande
  `--force`.

## Interface Python

`evaluate(tiles, links, split, scores, declaration, fa_rates, min_healthy=100)` : chaque tuile
doit porter `acquisition_id`.
