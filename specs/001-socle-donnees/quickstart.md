# Quickstart : valider le socle de données

Prérequis : `uv sync` fait, données présentes dans `data/raw`.
Références : [contrat de la commande](./contracts/cli.md), [modèle de données](./data-model.md).

## 1. Tests rapides (sans données)

```
uv run pytest
```

Attendu : tous verts. Ils couvrent les transformations d'orientation, le rattachement des
défauts aux tuiles, la règle de statut, le découpage en lots et la lecture des formats, sur de
petites images synthétiques.

## 2. Préparation complète

```
uv run defects-data all
```

Attendu : code de sortie 0, une ligne de résumé par étape, et dans `data/processed` :
`catalog.json`, `annotations.json`, `tiles.csv`, `tile_defects.csv`, `report.md` ; dans
`splits/` : `split-<id>.json` et `current.json`. Moins de 30 minutes à la première exécution
(SC-006).

## 3. Contrôles automatiques sur les vraies données

```
uv run pytest -m slow
```

Attendu : tous verts. Ils vérifient :

- tout fichier de `data/raw` est rattaché ou écarté avec une raison (SC-001) ;
- les totaux par classe du rapport égalent ceux des jeux principaux (SC-003) ;
- aucun panneau dans deux lots (SC-004) ;
- deux exécutions donnent des fichiers identiques (SC-005) ;
- la liste, les tailles et les dates des fichiers de `data/raw` sont inchangées (SC-007).

## 4. Contrôle visuel des annotations (SC-002)

```
uv run defects-data preview --acquisition <id> --out data/processed/preview
```

À faire sur trois acquisitions, dont une annotée sur une variante tournée (par exemple celle de
`C_3`) : ouvrir les vignettes produites et vérifier que chaque contour entoure bien le défaut
visible. Si un contour tombe à côté, l'orientation retenue est fausse : relever le seuil de
rattachement et relancer.

## 5. Lecture du rapport (SC-008)

Ouvrir `data/processed/report.md` : on doit y lire sans calcul le nombre de panneaux,
d'acquisitions, de tuiles par statut et de défauts de corrosion par lot, ainsi que la liste
des fichiers écartés et des acquisitions signalées.

## 6. Étape isolée

```
uv run defects-data split --folds 4
```

Attendu : un nouveau fichier dans `splits/`, l'ancien conservé, `current.json` mis à jour.
Avec `--folds 11` : refus, code de sortie 2.
