# Quickstart : valider la mesure sur tous les défauts

## 1. Tests rapides

```
uv run pytest
```

Attendu : tous verts, dont l'égalité entre la mesure principale et la somme des types (SC-001),
l'identité avec l'ancien protocole sous `--main-group corrosion` (SC-002) et l'absence de
« fausse alarme » dans le rapport (SC-003).

## 2. Réévaluer les méthodes

```
for m in random pixels knn-dinov2-s14 probe-dinov2-s14-eq seghead-dinov2-s14; do
  P=data/processed/predictions/$m
  uv run defects-eval run --force --scores $P/scores.csv --declaration $P/declaration.json \
    $( [ -f $P/points.csv ] && echo --points $P/points.csv )
done
```

Attendu : chaque ligne de résumé annonce 206 défauts mesurés et 63 écartés.

## 3. Apprendre sur tous les types

```
uv run --group ml python experiments/probe_dino.py --target all --weighting defects \
    --name probe-dinov2-s14-tous
```

puis l'évaluer avec la commande affichée (SC-005).

## 4. Contrôles sur les vraies données

```
uv run pytest -m slow
```

## 5. Journal

`experiments/JOURNAL.md` donne les chiffres sur tous les défauts (SC-004).
