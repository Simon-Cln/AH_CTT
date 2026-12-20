# Détection de défauts sur carlingues d'hélicoptère

But : détecter automatiquement les défauts (corrosion en priorité, puis rayures, abrasion, chocs)
sur des scans de carlingues. Contrainte principale : très peu de défauts annotés.

## Données

```
data/raw/20251006/         session du 6 oct. 2025 (9 scans, 8 annotés)
data/raw/20251015/         session du 15 oct. 2025 (incomplète : F_3 n'existe qu'en .bmp)
data/raw/experimentation/  3 scans ré-annotés plus finement (F_1, F_3B_, C_3-gamma_2)
data/processed/            tout ce qui est dérivé (tuiles, masques, index) — à créer
```

- `data/raw` est **immuable** (un hook bloque toute écriture). Tout dérivé va dans `data/processed`.
- `data/` n'est pas dans git. Ne jamais y ajouter d'image ni la copier ailleurs.
- Scans : niveaux de gris 8 bits, 16 384 px sur 35 000 à 60 000 px. Ne jamais charger un scan
  entier en mémoire sans nécessité : lire par fenêtres ou par tuiles.
- Un même scan existe en plusieurs formats (`raw`, `bmp`, `tiff`, `png`, `jpg`) et en variante
  `gamma-2` / `gamma_2`. Préférer un format sans perte ; le `jpg` seulement s'il n'y a rien d'autre.
  Les suffixes `A` / `B` semblent être des moitiés d'un même panneau (à confirmer).
- Annotations : JSON X-AnyLabeling à côté de l'image (`shapes[].label`, `shape_type`, `points`).
  Rectangles et polygones sont mélangés ; un rectangle n'est pas un masque précis.
  Les coordonnées se rapportent à l'image nommée dans `imagePath` (attention aux variantes
  tournées : `experimentation/F_1` est en 43 000 x 16 384, `20251015/F_1` en 16 384 x 43 000).
- Classes : `corrosion`, `pit_corrosion`, `dark_spots`, `scratch`, `abrasion`, `indent`, `unknown`.

## Règles de méthode (non négociables)

1. **Découpage entraînement / test par panneau entier**, jamais par tuile. Les moitiés A/B et les
   variantes de format d'un même panneau restent dans le même lot.
2. Toute métrique annoncée précise le découpage utilisé et le nombre de défauts dans le lot de test.
3. Une zone non annotée n'est pas forcément saine : les annotations sont incomplètes sur certains
   scans (comparer `20251015/F_1.json`, 26 formes, à `experimentation/F_1.json`, 63 formes).
4. Graines aléatoires fixées et configuration enregistrée pour chaque expérience.

## Commandes

```
uv sync                 # installe l'environnement
uv run pytest           # tests rapides (les tests marqués slow sont exclus)
uv run pytest -m slow   # tests qui lisent les vraies images
uv run ruff check .     # lint
uv run ruff format .    # formatage
```

## Organisation du travail

- Code dans `src/defect_detection`, tests dans `tests`.
- Le pipeline (données, découpage en tuiles, évaluation) se spécifie avant d'être codé.
  L'exploration de modèles se fait par expériences suivies, pas par spécifications.
- Hooks Claude (`.claude/settings.json`) : protection de `data/raw`, ruff après chaque édition,
  tests rapides en fin de tour.
