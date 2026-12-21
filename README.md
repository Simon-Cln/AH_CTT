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
| Classifieur appris sur les défauts annotés | Mesuré ; réglage de référence retenu |
| Outil de détection sur un scan quelconque | Fait |
| Site local d'inspection | Fait, première version |

Cadre : les zones annotées sont des défauts ; personne ne peut en certifier d'autres ; on
cherche à trouver les défauts, sans distinguer leur type.

Part des défauts connus retrouvés, en validation croisée par panneau entier, chaque défaut étant
comparé aux tuiles sans annotation de son propre scan (206 défauts mesurés, 63 écartés faute de
telles tuiles sur leur scan) :

| Méthode | Pour 1 % de tuiles sans annotation signalées | Pour 5 % |
|---|---|---|
| Hasard | 5,8 % | 15,0 % |
| Plus proche voisin sur descripteurs DINOv2 | 4,9 % | 19,4 % |
| Classifieur linéaire sur descripteurs DINOv2 | 51,0 % | 79,1 % |
| Le même, en exigeant une réaction au bon endroit | 37,4 % | 68,9 % |

Une tuile sans annotation signalée n'est pas forcément une erreur : seuls les plus gros défauts
sont annotés. Ce taux mesure la part de surface à regarder. Ces chiffres viennent du meilleur de
plusieurs réglages essayés sur les mêmes panneaux ; ils restent à confirmer sur des pièces
nouvelles. Détail, vérifications et limites : [experiments/JOURNAL.md](experiments/JOURNAL.md).

## Les données en bref

- 10 panneaux, 33 scans distincts, 269 défauts annotés dont 206 de corrosion.
- Scans en niveaux de gris de 16 384 px sur 35 000 à 60 000 px, découpés en 40 824 tuiles de
  1 024 px.
- Un nom de fichier n'identifie pas un scan : des fichiers de même nom sont parfois des scans
  différents de la même pièce. Les images sont donc regroupées par comparaison de contenu.
- Les annotations sont très incomplètes : seuls les plus gros défauts visibles sont marqués.
  Une tuile sans annotation n'est donc pas forcément sans défaut.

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
uv run --group ml defects-detect scan chemin/du/scan.raw  # zones suspectes d'un scan
```

`defects-data all` produit le catalogue, les annotations normalisées, l'index des tuiles, le
découpage en lots et un rapport de synthèse.

### Détecter les zones suspectes d'un scan

```
uv run --group ml python experiments/probe_dino.py --target all --weighting defects --final defauts
uv run --group ml defects-detect scan data/raw/20251015/C_6.raw --share 0.01
```

La première commande produit, une fois, le modèle appris sur tous les défauts annotés. La
seconde écrit dans `data/processed/detections/<scan>/` une carte (`carte.jpg`), la liste des
zones classées de la plus suspecte à la moins suspecte (`zones.csv`) et un résumé
(`resume.json`). `--share` règle la part de la surface de la pièce à signaler.

À savoir : les zones sont des endroits à regarder, pas des défauts certifiés ; l'outil signale
toujours quelque chose, même sur une pièce sans défaut. Les cases signalées proches (128 px au
plus) forment une seule zone, et les zones d'une seule case ne sont pas listées : elles restent
en rouge sur la carte et sont décomptées dans le résumé. `--merge-distance` et `--min-cells`
règlent ces deux points.

### Inspecter un scan dans le navigateur

![Démonstration du site d'inspection sur une pièce factice](docs/demo.gif)

*Démonstration enregistrée sur une pièce factice, fabriquée pour l'occasion : aucune donnée
réelle n'y figure, et elle ne dit rien de la qualité de détection.*

```
uv sync --group ml --group web
cd web && npm install && npm run build && cd ..
uv run --group ml --group web defects-web
```

Le site s'ouvre sur `http://127.0.0.1:8765`. Il ne tourne que sur le poste : aucune image, aucun
résultat ne sort, polices et bibliothèques sont embarquées.

Le site montre le travail du détecteur comme un contrôle par ressuage : un trait parcourt la
pièce et dépose un voile blanc de révélateur, et la couleur ressort là où la surface réagit, en
taches qui s'étalent. Les outils sont dans une barre de pictogrammes en haut de la pièce ; le
bouton « ? » ouvre l'aide (clavier et lecture des résultats). Les zones sont ensuite entourées et numérotées ; chacune est montrée par un
extrait de la surface réelle, et une lampe rasante fait ressortir le relief sous le curseur. Les
taches sont un dessin des cases signalées ; les zones et leurs mesures sont exactement celles de
la commande `defects-detect`.

Clavier : `↓` et `↑` pour passer d'une zone à l'autre, `Échap` pour revenir à la pièce entière,
`H` pour masquer taches et cercles, `R` pour le révélateur, `A` pour comparer avec les annotations
(superposées, puis en rideau), `L` pour la lampe rasante, `M` pour le pied à coulisse, `Espace`
pour la ronde d'inspection, `S` pour le crépitement, `?` pour l'aide.

La comparaison avec l'annotateur donne le nombre d'annotations du scan qu'une zone recoupe. Ce
n'est pas une mesure de performance : l'annotateur n'a marqué que les plus gros défauts, et la
référence reste la validation croisée.

### Évaluer un détecteur

Un détecteur fournit deux fichiers :

- un CSV `tile_id,score`, où un score plus haut signifie une tuile plus suspecte, couvrant
  toutes les tuiles sans annotation et avec défaut ;
- une déclaration JSON : `split_id`, `method`, `params`, `code_version`, `seed`,
  `cross_validated: true`.

Le protocole refuse toute entrée incomplète ou basée sur un autre découpage, puis mesure la
part des défauts connus retrouvés, tous types confondus, quand 1 % et 5 % des tuiles sans
annotation sont signalées, par scan, par panneau et par lot. Le seuil est déterminé scan par scan ; les défauts d'un scan qui n'a pas de tuile sans annotation utilisable sont
écartés et décomptés.

Avec un troisième fichier, `--points` (CSV `tile_id,x,y,score` des endroits où le détecteur
réagit), le protocole ajoute une mesure localisée : un défaut n'est retrouvé que si une
réaction tombe sur lui, à 32 px près. Tout résultat se compare à la référence `random` : un défaut touche plusieurs tuiles,
donc le hasard retrouve plus de défauts que la part de tuiles signalées.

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
web/                    site local d'inspection (React, OpenSeadragon, GSAP)
data/                   données brutes et produits dérivés, hors git
```

## Développement

```
uv run pytest           # tests rapides, sans données
uv run pytest -m slow   # tests sur les vraies données, après defects-data all
uv run ruff check .     # lint
uv run ruff format .    # formatage
cd web && npm test      # logique du site
```

Les fonctionnalités du pipeline suivent Spec Kit : spécification, plan, tâches, puis
implémentation, dans `specs/`. L'exploration de modèles se fait par expériences consignées
dans le journal.
