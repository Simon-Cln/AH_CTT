# Contrat : commande `defects-detect`

Commande : `uv run --group ml defects-detect scan <fichier> [options]`

| Option | Défaut | Rôle |
|---|---|---|
| `--model-dir` | `data/processed/models/defauts` | Dossier du modèle. |
| `--share` | `0.01` | Part de la surface de la pièce à signaler, dans `]0, 1]`. |
| `--out-dir` | `data/processed/detections/<nom du scan>` | Dossier des résultats. |
| `--raw-dir` | `data/raw` | Données brutes à protéger. |
| `--batch-size` | `32` | Tuiles décrites à la fois. |

## Codes de sortie

| Code | Sens |
|---|---|
| `0` | Résultats écrits. |
| `1` | Erreur inattendue. |
| `2` | Mauvais usage : fichier absent, illisible, tronqué ou trop petit ; modèle absent ; part invalide ; dossier de sortie dans les données brutes ; composants `ml` absents. |

## Garanties

- Le scan n'est jamais modifié ; rien n'est écrit sous `--raw-dir`.
- En cas de code `2`, aucun fichier de résultat n'est écrit.
- Sortie standard : une ligne de résumé (zones, part signalée, dossier).

## Produire le modèle

`uv run --group ml python experiments/probe_dino.py --target all --weighting defects --final defauts`

## Interface Python

`defect_detection.detect.detect_scan(path, model, describe, share, out_dir)` : `describe` reçoit
un lot de tuiles `uint8 [B, H, W]` et renvoie leurs descripteurs `[B, N, C]`, les `N` cases
étant rangées ligne par ligne.
