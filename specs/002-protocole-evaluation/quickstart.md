# Quickstart : valider le protocole d'évaluation

Prérequis : socle de données produit (`uv run defects-data all`).
Références : [contrat de la commande](./contracts/cli.md), [modèle de données](./data-model.md).

## 1. Tests rapides

```
uv run pytest
```

Attendu : tous verts. Ils couvrent les valeurs connues d'avance (détecteur parfait, inversé,
constant), la règle de seuil et ses ex æquo, l'invariance aux transformations croissantes, les
tuiles non vérifiées et hors pièce, tous les refus, et les deux références sur le jeu
synthétique (SC-001, SC-002, SC-003).

## 2. Référence au hasard

```
uv run defects-eval baseline --method random --seed 0
uv run defects-eval run --scores data/processed/predictions/random/scores.csv \
    --declaration data/processed/predictions/random/declaration.json
```

Attendu : code 0, un dossier `data/processed/evaluations/random-<split_id>/`. Dans le rapport,
la part de défauts de corrosion retrouvés reste faible et la séparation globale est proche
de 0,5.

## 3. Référence sur les pixels

```
uv run defects-eval baseline --method pixels
uv run defects-eval run --scores data/processed/predictions/pixels/scores.csv \
    --declaration data/processed/predictions/pixels/declaration.json
```

Attendu : code 0. Les étapes 2 et 3 réunies prennent moins de 10 minutes (SC-005).

## 4. Contrôles sur les vraies données

```
uv run pytest -m slow
```

Attendu : tous verts. Ils vérifient la cohérence des effectifs avec le socle, la reproductibilité
(SC-003), la référence au hasard (SC-006) et l'absence de modification des données brutes et des
produits du socle (SC-008).

## 5. Refus

```
uv run defects-eval run --scores <scores> --declaration <déclaration au split_id modifié>
```

Attendu : code 2, message nommant les deux découpages, aucun fichier produit.

## 6. Lecture du rapport (SC-007)

Ouvrir `report.md` : la première table donne, pour 1 % et 5 % de fausses alarmes, la part des
défauts de corrosion retrouvés, sa moyenne et son écart entre lots, et les effectifs.
