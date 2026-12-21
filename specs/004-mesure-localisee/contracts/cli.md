# Contrat : évolution de `defects-eval run`

Écarts par rapport à [002](../../002-protocole-evaluation/contracts/cli.md) et
[003](../../003-seuil-par-scan/contracts/cli.md).

## Nouvelles options

| Option | Défaut | Rôle |
|---|---|---|
| `--points` | absent | Fichier CSV des réactions (`tile_id,x,y,score`). Sans lui, pas de mesure localisée. |
| `--tolerance` | `32` | Élargissement des boîtes de défaut, en pixels du scan. Négatif = refus (code 2). |

## Lecture supplémentaire

Avec `--points`, la commande lit aussi `annotations.json` (boîtes des défauts) ; son absence est
un prérequis manquant (code 2).

## Ligne de résumé

Avec `--points`, la ligne de résumé donne les deux mesures : par tuile, puis localisée.

## Refus

Un fichier de réactions introuvable, sans les colonnes attendues, ou contenant une tuile
inconnue, une position hors de la tuile ou un score invalide provoque un refus (code 2), sans
fichier produit.

## Interface Python

`evaluate(..., reactions=None, boxes=None, tolerance=32)` : `reactions` est la liste des lignes
du CSV ; `boxes` associe chaque identifiant de défaut à sa boîte `[x0, y0, x1, y1]` dans le repère
du scan. Chaque tuile doit alors porter `x`, `y` et `size`.
