# Quickstart : valider le seuil par scan

Prérequis : socle produit, scores des méthodes déjà mesurées dans
`data/processed/predictions/`.

## 1. Tests rapides

```
uv run pytest
```

Attendu : tous verts, dont le cas à deux scans d'échelles différentes (SC-001), le cas à un
scan par lot identique à 002 (SC-002) et le décompte des défauts écartés (SC-003).

## 2. Réévaluer les méthodes

```
for m in random pixels knn-dinov2-s14 probe-dinov2-s14; do
  uv run defects-eval run --force \
    --scores data/processed/predictions/$m/scores.csv \
    --declaration data/processed/predictions/$m/declaration.json
done
```

Attendu : code 0 pour chacune, en moins de 10 secondes (SC-005). Chaque ligne de résumé
annonce 51 défauts de corrosion écartés, et chaque rapport contient un tableau par scan.

## 3. Contrôles sur les vraies données

```
uv run pytest -m slow
```

Attendu : tous verts. Ils vérifient que défauts mesurés et défauts écartés font bien le total
des défauts annotés (SC-003).

## 4. Journal

`experiments/JOURNAL.md` donne, pour chaque méthode, l'ancien chiffre (protocole 002) et le
nouveau (SC-004).
