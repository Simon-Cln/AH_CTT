# Quickstart : valider l'outil de détection

Prérequis : socle produit, descripteurs en cache, `uv sync --group ml`.

## 1. Tests rapides

```
uv run pytest
```

Attendu : tous verts ; ils couvrent la chaîne complète avec un descripteur factice.

## 2. Produire le modèle

```
uv run --group ml python experiments/probe_dino.py --target all --weighting defects --final defauts
```

Attendu : `data/processed/models/defauts/model.npz` et `model.json`, ce dernier indiquant
269 défauts et 9 panneaux (`C_6`, jamais annoté, n'en fait pas partie).

## 3. Un scan jamais annoté

```
uv run --group ml defects-detect scan data/raw/20251015/C_6.raw
```

Attendu : code 0 en moins de 5 minutes (SC-001) ; `carte.jpg`, `zones.csv` et `resume.json` dans
`data/processed/detections/C_6/`. Aucun avertissement : le panneau `C_6` n'a pas servi à
l'apprentissage.

## 4. Deux réglages

```
uv run --group ml defects-detect scan data/raw/20251015/C_6.raw --share 0.05 \
    --out-dir data/processed/detections/C_6-5pct
```

Attendu : plus de surface signalée, qui contient celle du réglage par défaut (SC-004).

## 5. Contrôle de cohérence sur un scan annoté

```
uv run --group ml defects-detect scan data/raw/20251015/C_3.raw
```

Attendu : les zones recouvrent une majorité des défauts annotés (SC-005). Le résumé prévient que
le modèle a déjà vu ce panneau.

## 6. Contrôles automatiques

```
uv run pytest -m slow
```
