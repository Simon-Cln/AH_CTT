# Détection de défauts sur carlingues d'hélicoptère

Détecter automatiquement les défauts de surface, la corrosion en priorité, sur des scans de
carlingues d'hélicoptère. La difficulté principale : très peu de défauts annotés.

Les images ne font pas partie de ce dépôt. Il contient le code, les spécifications, le
découpage en lots et le journal des expériences.

## État du projet

| Étape | État |
|---|---|
| Socle de données : catalogue, annotations, tuiles, découpage en lots | Fait |
| Protocole d'évaluation (seuil par scan) et références sans apprentissage | Fait |
| Détection d'anomalies sans annotation (plus proche voisin, DINOv2) | Essayé, pas mieux que le hasard |
| Classifieur appris sur les défauts annotés | Premier résultat net, à consolider |

Part des défauts de corrosion retrouvés, en validation croisée par panneau entier, chaque
défaut étant comparé aux tuiles saines de son propre scan (155 défauts mesurés, 51 écartés
faute de tuiles saines sur leur scan) :

| Méthode | À 1 % de fausses alarmes | À 5 % |
|---|---|---|
| Hasard | 5,2 % | 14,2 % |
| Plus proche voisin sur descripteurs DINOv2 | 1,9 % | 14,8 % |
| Classifieur linéaire sur descripteurs DINOv2 | 54,2 % | 80,6 % |
| Le même, en exigeant une réaction au bon endroit | 38,7 % | 68,4 % |

Le classifieur retrouve quatre grands défauts sur cinq, mais seulement un petit défaut (moins de
100 px) sur deux. Ces chiffres viennent du meilleur de plusieurs réglages essayés sur les mêmes
panneaux ; ils restent à confirmer sur des pièces nouvelles. Détail, vérifications et limites :
[experiments/JOURNAL.md](experiments/JOURNAL.md).

## Les données en bref

- 10 panneaux, 33 scans distincts, 269 défauts annotés dont 206 de corrosion.
- Scans en niveaux de gris de 16 384 px sur 35 000 à 60 000 px, découpés en 40 824 tuiles de
  1 024 px.
- Un nom de fichier n'identifie pas un scan : des fichiers de même nom sont parfois des scans
  différents de la même pièce. Les images sont donc regroupées par comparaison de contenu.
- Les annotations sont très incomplètes : seuls les plus gros défauts visibles sont marqués.
  Une tuile « saine » est une tuile sans défaut annoté ; le taux de fausses alarmes est donc un
  majorant.

Le détail des constats est dans
[specs/001-socle-donnees/research.md](specs/001-socle-donnees/research.md).

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/) et Python 3.12 ou 3.13.

```
uv sync                # environnement de base
uv sync --group ml     # ajoute PyTorch et timm, pour les expériences
```

Les données brutes se placent dans `data/raw/`, qui n'est jamais versionné ni modifié.

## Utilisation

```
uv run defects-data all                                   # prépare les données dans data/processed
uv run defects-eval baseline --method random              # scores d'une référence
uv run defects-eval run --scores S.csv --declaration D.json   # évalue des scores
uv run python experiments/apercu.py F_1-03 C_3-02         # page locale d'aperçu des tuiles
```

`defects-data all` produit le catalogue, les annotations normalisées, l'index des tuiles, le
découpage en lots et un rapport de synthèse.

### Évaluer un détecteur

Un détecteur fournit deux fichiers :

- un CSV `tile_id,score`, où un score plus haut signifie une tuile plus suspecte, couvrant
  toutes les tuiles saines et avec défaut ;
- une déclaration JSON : `split_id`, `method`, `params`, `code_version`, `seed`,
  `cross_validated: true`.

Le protocole refuse toute entrée incomplète ou basée sur un autre découpage, puis mesure la
part des défauts de corrosion retrouvés à 1 % et 5 % de fausses alarmes, par scan, par panneau
et par lot. Le seuil est déterminé scan par scan ; les défauts d'un scan sans tuile saine sont
écartés et décomptés.

Avec un troisième fichier, `--points` (CSV `tile_id,x,y,score` des endroits où le détecteur
réagit), le protocole ajoute une mesure localisée : un défaut n'est retrouvé que si une
réaction tombe sur lui, à 32 px près. Tout résultat se compare à la référence `random` : un défaut touche plusieurs tuiles,
donc le hasard retrouve plus de défauts que le taux de fausses alarmes.

### Expériences

```
caffeinate -ims uv run --group ml python experiments/extract_features.py   # descripteurs, une fois
uv run --group ml python experiments/probe_dino.py                         # classifieur supervisé
uv run --group ml python experiments/knn_dino.py                           # plus proche voisin
```

Chaque script affiche la commande d'évaluation à lancer ensuite.

## Règles de méthode

Elles sont fixées dans la [constitution](.specify/memory/constitution.md) :

1. `data/raw` est immuable ; tout produit dérivé va dans `data/processed` et se régénère.
2. Le découpage entraînement / test se fait par panneau entier, jamais par tuile.
3. Toute mesure cite son découpage et le nombre de défauts sur lequel elle repose.
4. Chaque expérience enregistre sa configuration, sa graine et la version du code.
5. Toute méthode se compare à une référence simple mesurée sur le même découpage.

## Organisation du dépôt

```
src/defect_detection/   socle de données et protocole d'évaluation
experiments/            scripts d'expérience et journal
specs/                  spécifications, plans et tâches (Spec Kit)
splits/                 découpages en lots, versionnés
tests/                  tests rapides (données synthétiques) et lents (vraies données)
data/                   données brutes et produits dérivés, hors git
```

## Développement

```
uv run pytest           # tests rapides, sans données
uv run pytest -m slow   # tests sur les vraies données, après defects-data all
uv run ruff check .     # lint
uv run ruff format .    # formatage
```

Les fonctionnalités du pipeline suivent Spec Kit : spécification, plan, tâches, puis
implémentation, dans `specs/`. L'exploration de modèles se fait par expériences consignées
dans le journal.
