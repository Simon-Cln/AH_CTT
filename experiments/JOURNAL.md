# Journal des expériences

Toutes les mesures suivent le protocole d'évaluation sur le découpage `15ec7bc4d0fb` (5 lots,
par panneau entier). Les résultats détaillés sont dans `data/processed/evaluations/` (hors git).

Cadre fixé le 2026-12-21 : les zones annotées sont des défauts ; il n'y a pas d'expert pour en
certifier d'autres ; on cherche à trouver les défauts, sans distinguer leur type.

## Résultats en vigueur (protocole 005 : tous les défauts, sans distinction de type)

206 défauts mesurés sur 9 panneaux ; 63 écartés (scan `F_1-03`, sans tuile sans annotation
utilisable). « Pour 1 % » : en acceptant que 1 % des tuiles sans annotation soient signalées.
Une tuile sans annotation signalée n'est pas forcément une erreur.

| Méthode | Par tuile, pour 1 % | Par tuile, pour 5 % | Au bon endroit, pour 1 % | Au bon endroit, pour 5 % |
|---|---|---|---|---|
| `random` (graine 0) | 12 / 206 (5,8 %) | 31 / 206 (15,0 %) | — | — |
| `pixels` (taches sombres) | 4 / 206 (1,9 %) | 20 / 206 (9,7 %) | — | — |
| `knn-dinov2-s14` | 10 / 206 (4,9 %) | 40 / 206 (19,4 %) | — | — |
| `probe-dinov2-s14` | 84 / 206 (40,8 %) | 151 / 206 (73,3 %) | 64 / 206 (31,1 %) | 129 / 206 (62,6 %) |
| `seghead-dinov2-s14` | 98 / 206 (47,6 %) | 161 / 206 (78,2 %) | 76 / 206 (36,9 %) | 133 / 206 (64,6 %) |
| **`probe-dinov2-s14-eq`** (appris sur la corrosion) | **105 / 206 (51,0 %)** | **163 / 206 (79,1 %)** | **77 / 206 (37,4 %)** | **142 / 206 (68,9 %)** |
| `probe-dinov2-s14-tous` (appris sur tous les types) | 99 / 206 (48,1 %) | 164 / 206 (79,6 %) | 77 / 206 (37,4 %) | 138 / 206 (67,0 %) |
| `probe-dinov2-s14-tous-net1` (un tour de nettoyage) | 102 / 206 (49,5 %) | 161 / 206 (78,2 %) | 75 / 206 (36,4 %) | 131 / 206 (63,6 %) |
| `probe-dinov2-s14-tous-net3` (trois tours) | 96 / 206 (46,6 %) | 148 / 206 (71,8 %) | 64 / 206 (31,1 %) | 118 / 206 (57,3 %) |

Les tableaux qui suivent, jusqu'aux entrées datées, sont ceux des protocoles précédents,
centrés sur la corrosion. Ils sont conservés pour mémoire.

## Résultats sur la corrosion seule (protocole 003 : seuil par scan)

155 défauts de corrosion mesurés sur 7 panneaux ; 51 écartés (scan `F_1-03`, sans tuile saine).

| Méthode | Code | À 1 % | À 5 % | Moyenne entre lots à 5 % |
|---|---|---|---|---|
| `random` (graine 0) | `8bc18f3` | 8 / 155 (5,2 %) | 22 / 155 (14,2 %) | — |
| `pixels` (taches sombres) | `8bc18f3` | 0 / 155 (0,0 %) | 15 / 155 (9,7 %) | — |
| `knn-dinov2-s14` | `6b69ba4` | 3 / 155 (1,9 %) | 23 / 155 (14,8 %) | — |
| `probe-dinov2-s14` | `ab2300b` | 64 / 155 (41,3 %) | 117 / 155 (75,5 %) | 65,7 % ± 25,7 |

### Au bon endroit ? (mesure localisée, protocole 004, tolérance 32 px)

Un défaut n'est retrouvé que si une des dix réponses les plus fortes d'une tuile tombe sur sa
boîte. Même taux de fausses alarmes que la mesure par tuile.

| Méthode | Par tuile à 1 % | Localisée à 1 % | Par tuile à 5 % | Localisée à 5 % |
|---|---|---|---|---|
| `probe-dinov2-s14` | 64 / 155 (41,3 %) | 49 / 155 (31,6 %) | 117 / 155 (75,5 %) | 95 / 155 (61,3 %) |
| `probe-dinov2-s14-x2` | 68 / 155 (43,9 %) | 46 / 155 (29,7 %) | 116 / 155 (74,8 %) | 83 / 155 (53,5 %) |
| `probe-dinov2-s14-poly` | 53 / 155 (34,2 %) | 37 / 155 (23,9 %) | 119 / 155 (76,8 %) | 91 / 155 (58,7 %) |
| `probe-dinov2-s14-x2-poly` | 71 / 155 (45,8 %) | 43 / 155 (27,7 %) | 123 / 155 (79,4 %) | 88 / 155 (56,8 %) |
| **`probe-dinov2-s14-eq`** | **84 / 155 (54,2 %)** | **60 / 155 (38,7 %)** | **125 / 155 (80,6 %)** | **106 / 155 (68,4 %)** |
| `probe-dinov2-s14-x2-eq` | 86 / 155 (55,5 %) | 52 / 155 (33,5 %) | 118 / 155 (76,1 %) | 85 / 155 (54,8 %) |
| `seghead-dinov2-s14` | 76 / 155 (49,0 %) | 55 / 155 (35,5 %) | 125 / 155 (80,6 %) | 101 / 155 (65,2 %) |

Lecture : environ un défaut sur cinq compté « retrouvé » par tuile l'était grâce à une réaction
située ailleurs dans la tuile. Les rectangles larges restent faciles à toucher.

**À lire avec ces chiffres** (information du 2026-12-21) : l'annotateur n'a marqué que les
plus gros défauts visibles, et il en manque beaucoup. Les tuiles « saines » contiennent donc des
défauts non annotés. Conséquences : le taux de fausses alarmes est un majorant, la part de
défauts retrouvés ne porte que sur les gros défauts annotés, et les exemples négatifs
d'apprentissage sont bruités. La page `experiments/revue.py` sert à faire juger les alarmes non
annotées par l'annotateur ou un expert ; elle n'a pas encore été remplie.

## Résultats obsolètes (protocole 002 : seuil par lot)

Conservés pour mémoire. Ils comparaient les défauts de `F_1-03` aux tuiles saines d'un autre
scan, ce qui gonflait le lot `F_1` (voir `specs/003-seuil-par-scan`).

| Date | Méthode | Code | À 1 % | À 5 % | Séparation globale (corrosion, par lot) |
|---|---|---|---|---|---|
| 2026-12-20 | `random` (graine 0) | `8bc18f3` | 11 / 206 (5,3 %) | 28 / 206 (13,6 %) | 0,45 à 0,57 |
| 2026-12-20 | `pixels` (taches sombres) | `8bc18f3` | 0 / 206 (0,0 %) | 13 / 206 (6,3 %) | 0,61 à 0,84 |
| 2026-12-21 | `knn-dinov2-s14` | `6b69ba4` | 2 / 206 (1,0 %) | 18 / 206 (8,7 %) | 0,44 à 0,59 |
| 2026-12-21 | `probe-dinov2-s14` | `ab2300b` | 120 / 206 (58,3 %) | 178 / 206 (86,4 %) | 0,84 à 0,95 |

## 2026-12-21 — `knn-dinov2-s14` : plus proche voisin sur descripteurs DINOv2

**Idée** : type PatchCore / AnomalyDINO. Mémoire de descripteurs de tuiles saines des autres
lots (8 par tuile, 101 432 au total) ; score d'une tuile = moyenne des 1 % plus grandes
distances au plus proche voisin. Modèle `vit_small_patch14_dinov2.lvd142m`, entrée 448 px.

**Résultat** : pas mieux que le hasard (séparation globale autour de 0,5 dans tous les lots).

**Pourquoi** (contrôle visuel sur `C_3-02` et `F_2-02`) :

- Les tuiles saines les plus suspectes sont des bords de trous, des limites de pièce et des
  transitions sombre / clair : la méthode signale ce qui est rare, et c'est la géométrie qui
  est rare, pas la corrosion.
- Les tuiles avec défaut se classent au milieu des tuiles saines (rangs 30 % à 86 % sur
  `C_3-02`, 1 % à 67 % sur `F_2-02`).
- Beaucoup de tuiles « saines » portent des piqûres et des marques visibles non annotées : la
  corrosion annotée ne se distingue pas, en texture, de ce que la mémoire contient déjà.
- Les scans mêlent zones nettes et zones floues, ce qui ajoute de la variabilité sans rapport
  avec les défauts.

**Conclusion** : la détection d'anomalies « tout ce qui est inhabituel » ne correspond pas à
« corrosion annotée » sur ces données. Suite : apprendre directement à partir des défauts
annotés (`probe_dino.py`).

**Durée** : 23 min pour la notation (mesuré) et une dizaine de minutes pour la mémoire
(estimé d'après le débit), Mac éveillé. Le calcul se fige si le Mac se met en veille.

## 2026-12-21 — `probe-dinov2-s14` : classifieur linéaire appris sur les défauts annotés

**Idée** : régression logistique sur les descripteurs DINOv2 (mêmes descripteurs que ci-dessus,
calculés une fois et mis en cache). Positifs : cases de la grille recouvertes par une boîte de
défaut de corrosion (152 551 cases). Négatifs : 8 cases par tuile saine (101 432). Pour chaque
lot, apprentissage sur les autres lots uniquement. Score d'une tuile = moyenne de ses 1 %
réponses les plus fortes. Réglages fixés avant de voir les résultats.

**Résultat** : 58,3 % des défauts de corrosion retrouvés à 1 % de fausses alarmes, 86,4 % à 5 %
(moyenne entre lots 52,8 % ± 24,2 et 85,5 % ± 5,3). Le hasard donne 5,3 % et 13,6 %.

**Vérifications faites avant d'y croire**

- *Raccourci par style de scan ?* Non pour l'essentiel : au sein d'un même scan, la séparation
  entre tuiles de corrosion et tuiles saines vaut 0,87 en moyenne sur 11 scans (0,69 à 0,97),
  contre 0,58 pour le plus proche voisin et 0,52 pour le hasard.
- *Mais le lot 1 (`F_1`) est gonflé.* Ses défauts viennent surtout de `F_1-03`, dont aucune tuile
  n'est « saine » (annotation incomplète) ; ils sont donc comparés aux tuiles saines d'un autre
  scan, `F_1-01`. Au sein de `F_1-01`, la séparation n'est que de 0,78, alors que le lot affiche
  0,95. Sans le lot 1 : 74 / 151 (49,0 %) à 1 % et 126 / 151 (83,4 %) à 5 %.
- *Que regarde le modèle ?* (carte des réponses sur `C_3-02`, lot appris sans ce panneau)
  - Il répond sur de larges zones de surface très marquée, pas précisément sur les contours
    annotés ; les réponses les plus fortes tombent bien sur les taches sombres.
  - Les tuiles de corrosion les moins bien notées portent un seul petit défaut isolé : il ne
    déclenche aucune réponse.
  - Plusieurs fausses alarmes sont des surfaces piquées, non annotées, qui ressemblent à de la
    corrosion ; d'autres sont des bords flous.

**Conclusion** : le signal est réel et net, mais c'est un détecteur de « zone de surface
dégradée », pas encore de défaut individuel. Il retrouve les zones densément corrodées et manque
les petits défauts isolés.

**Limites à corriger**

1. Protocole : comparer les défauts d'un scan aux tuiles saines d'un autre scan fausse la
   mesure. À corriger dans la fonctionnalité 002 (seuil par scan, ou exclusion signalée).
2. Annotations : des zones corrodées non annotées comptent comme fausses alarmes, et les
   rectangles larges apprennent au modèle des zones plutôt que des défauts.
3. Résolution : une tuile de 1 024 px est réduite à 448 px ; un défaut de 34 px y occupe moins
   d'une case.

**Durée** : 12 min 34 s pour les descripteurs (une seule fois, 10,7 Go en cache), puis moins de
deux minutes pour apprendre, noter et évaluer.

## 2026-12-21 — `probe-dinov2-s14-x2` : le même classifieur à résolution deux fois plus fine

**Idée** : vérifier si les petits défauts isolés sont manqués parce que la tuile de 1 024 px
est réduite à 448 px. Chaque tuile est coupée en quatre morceaux de 512 px décrits séparément
(cases de 16 px au lieu de 32). Même classifieur, mêmes réglages. Code `f4c6fc6`.

**Résultat** : pas de gain.

| Mesure | Résolution de base | Résolution fine |
|---|---|---|
| Par tuile, à 1 % | 64 / 155 (41,3 %) | 68 / 155 (43,9 %) |
| Par tuile, à 5 % | 117 / 155 (75,5 %) | 116 / 155 (74,8 %) |
| Localisée, à 1 % | 49 / 155 (31,6 %) | 46 / 155 (29,7 %) |
| Localisée, à 5 % | 95 / 155 (61,3 %) | 83 / 155 (53,5 %) |

Les écarts sont plus petits que la variabilité entre lots (écart-type de 14 à 34 points sur la
mesure localisée). Scan par scan, c'est contrasté : mieux sur `F_1-01` (4 / 4 au lieu de 1 / 4)
et `F_2-02` à 1 % (10 au lieu de 2), moins bien sur `C_5-05` et `F_3-04`.

**Réserves**

- La mesure localisée désavantage un peu la résolution fine : dix réponses par tuile couvrent
  quatre fois moins de surface quand les cases sont quatre fois plus petites.
- Les morceaux de 512 px voient moins de contexte que la tuile entière.

**Conclusion** : la résolution seule n'est pas le levier. L'hypothèse « les petits défauts
sont manqués parce que l'image est trop réduite » n'est pas confirmée. Les pistes restantes
sont du côté des étiquettes (rectangles larges, oublis d'annotation) et du modèle (une tête qui
dessine les défauts plutôt qu'un classifieur de cases).

**Durée** : 50 min pour les descripteurs (43 Go en cache), puis une dizaine de minutes pour
apprendre, noter et évaluer.

## 2026-12-21 — Étiquettes : contours précis, puis poids égal par défaut

Trois variantes du classifieur linéaire, code `8d3b4d5`, mêmes descripteurs en cache.

### `-poly` : n'apprendre que sur les contours précis

**Idée** : les rectangles seraient des annotations larges qui apprennent des zones au modèle ;
ne garder comme positifs que les cases situées dans un polygone.

**Résultat** : pas de gain (37 et 91 défauts au bon endroit à 1 % et 5 %, contre 49 et 95), ni
à la résolution fine (43 et 88).

**Pourquoi l'idée était fausse** : sur les scans mesurés, c'est l'inverse de ce que je
supposais. Les rectangles entourent de petits défauts (72 défauts, taille médiane 95 px) et les
polygones de grandes zones (80 défauts, taille médiane 537 px). Apprendre sur les seuls
polygones, c'est apprendre sur les grandes zones.

### Ce que le modèle de base retrouve, par taille (au bon endroit, à 5 %)

| Taille du défaut | `probe-dinov2-s14` | `probe-dinov2-s14-eq` |
|---|---|---|
| Moins de 100 px | 24 / 49 (49 %) | 25 / 49 (51 %) |
| 100 à 300 px | 28 / 45 (62 %) | 33 / 45 (73 %) |
| 300 à 1 000 px | 17 / 28 (61 %) | 21 / 28 (75 %) |
| Plus de 1 000 px | 26 / 33 (79 %) | 27 / 33 (82 %) |

Le point faible est bien les petits défauts : un sur deux, contre quatre sur cinq pour les
plus grands.

### `-eq` : chaque défaut pèse autant à l'apprentissage

**Idée** : avec un poids égal par case, les grandes zones écrasent les petits défauts (une zone
de 1 000 px fournit cent fois plus de cases qu'un défaut de 100 px). On répartit un poids de 1
entre les cases de chaque défaut.

**Résultat** : le meilleur à ce jour. Au bon endroit : 60 / 155 (38,7 %) à 1 % et 106 / 155
(68,4 %) à 5 %, contre 49 et 95. Par tuile : 84 et 125, contre 64 et 117. La moyenne entre lots
à 5 % passe de 65,7 % ± 25,7 à 79,8 % ± 13,5 : le résultat est aussi plus régulier d'un
panneau à l'autre.

**Réserves**

- Le gain au bon endroit à 5 % (+11 défauts) vient pour l'essentiel d'un seul scan, `F_3-04`
  (22 → 29) ; ailleurs les écarts sont de un ou deux défauts, dans un sens ou dans l'autre.
- Les petits défauts ne progressent pas (25 / 49 contre 24 / 49) : le gain porte sur les
  défauts moyens.
- Cette variante a été retenue après avoir vu les résultats de plusieurs autres sur les mêmes
  panneaux. Le chiffre est donc un peu optimiste ; il devra être confirmé sur des pièces
  nouvelles.

**Conclusion** : la pondération par défaut est adoptée comme réglage de référence. Les petits
défauts isolés restent le problème ouvert, et ni la résolution, ni le choix des étiquettes, ni
la pondération ne l'ont réglé avec un classifieur de cases.

## 2026-12-21 — `seghead-dinov2-s14` : tête de segmentation, et le plafond des petits défauts

**Idée** : remplacer le classifieur de cases par une petite tête qui regarde le voisinage (deux
convolutions 3 x 3, 128 canaux), apprise 30 passages par lot. Positifs pondérés par défaut,
toutes les cases des tuiles saines en négatif, reste des tuiles avec défaut ignoré. Code
`db93be9`.

**Résultat** : jeu égal avec `probe-dinov2-s14-eq`, sans percée.

| Mesure | `probe-…-eq` | `seghead` | `probe-…-x2-eq` |
|---|---|---|---|
| Par tuile, à 1 % | 84 / 155 | 76 / 155 | 86 / 155 |
| Par tuile, à 5 % | 125 / 155 | 125 / 155 | 118 / 155 |
| Localisée, à 1 % | 60 / 155 | 55 / 155 | 52 / 155 |
| Localisée, à 5 % | 106 / 155 | 101 / 155 | 85 / 155 |
| Petits défauts (< 100 px), localisée à 5 % | 25 / 49 | 26 / 49 | 18 / 49 |

La tête est plus régulière d'un lot à l'autre (écart-type de 5 points par tuile à 5 %, contre
13,5), mais sa perte finale très basse (0,004 à 0,046) suggère qu'elle apprend par cœur ses
quelques centaines de tuiles positives.

**Le plafond des petits défauts** (`petits_defauts.py`, sur `probe-dinov2-s14-eq`)

Les 24 petits défauts manqués sont tous dans deux scans : `C_3-02` (11) et `F_2-02` (13). En les
regardant :

- Ils sont sur des surfaces couvertes de marques sombres du même aspect (taches, traînées), dont
  la plupart ne sont pas annotées. Rien ne distingue visuellement le défaut annoté de ses voisins.
- Les 25 petits défauts retrouvés sont au contraire des taches nettes, isolées sur un fond propre.

Le seuil d'un scan est fixé sur ses tuiles « saines » ; quand celles-ci portent les mêmes marques
que les défauts annotés, aucun modèle ne peut les séparer. Quatre leviers essayés (résolution,
étiquettes, pondération, tête de segmentation) butent sur le même demi.

**Conclusion** : sur les petits défauts, la limite est celle des annotations, pas du modèle. Sur
ces deux scans, il faut qu'un expert dise lesquelles des marques sont de la corrosion. D'ici là,
le réglage de référence reste `probe-dinov2-s14-eq` : plus simple que la tête de segmentation,
pour le même résultat (principe V).

**Durée** : 4 min 30 pour apprendre et noter les cinq lots.

## 2026-12-21 — `probe-dinov2-s14-tous` : apprendre sur tous les types de défauts

**Idée** : aligner l'apprentissage sur le nouvel objectif. Positifs : cases de tous les défauts
annotés (258 265 cases), et non de la seule corrosion. Même classifieur, pondération par
défaut. Code `4d7a13b`.

**Résultat** : équivalent au classifieur appris sur la corrosion seule.

| Mesure, pour 5 % de tuiles sans annotation signalées | Appris sur la corrosion | Appris sur tous les types |
|---|---|---|
| Par tuile | 163 / 206 (79,1 %) | 164 / 206 (79,6 %) |
| Au bon endroit | 142 / 206 (68,9 %) | 138 / 206 (67,0 %) |
| Au bon endroit, corrosion | 106 / 155 | 98 / 155 |
| Au bon endroit, `dark_spots` | 20 / 29 | 23 / 29 |
| Au bon endroit, `scratch` | 7 / 12 | 8 / 12 |
| Au bon endroit, `abrasion` | 8 / 8 | 8 / 8 |

**Lecture**

- Le classifieur appris sur la corrosion retrouvait déjà les autres types : pour lui, un défaut
  ressemble à un défaut, quelle que soit l'étiquette.
- Apprendre sur tous les types déplace un peu l'équilibre (plus de taches et de rayures, un peu
  moins de corrosion) sans changer le total. Les écarts sont de quelques défauts, en dessous de
  la variabilité entre lots.

**Conclusion** : pas de gain mesurable, pas de perte non plus. Pour l'outil final, on apprend
sur tous les types, parce que c'est la cible fixée et que cela utilise les 269 défauts
annotés ; le chiffre de référence reste de l'ordre de 4 défauts connus sur 5 retrouvés par
tuile, et 2 sur 3 au bon endroit, pour 5 % de tuiles sans annotation signalées.

## 2026-12-21 — Nettoyage des négatifs : apprendre malgré les oublis d'annotation

**Idée** : les tuiles sans annotation contiennent des défauts non annotés, présentés au
classifieur comme « sans défaut ». Après un premier apprentissage, on retire des négatifs les
10 % de cases que le classifieur juge les plus suspectes, puis on réapprend ; un tour ou trois.
Appris sur tous les types, pondération par défaut. Code `27210f1`.

**Résultat** : pas de gain avec un tour, une dégradation avec trois.

| Pour 5 % de tuiles sans annotation signalées | Sans nettoyage | Un tour | Trois tours |
|---|---|---|---|
| Par tuile | 164 / 206 | 161 / 206 | 148 / 206 |
| Au bon endroit | 138 / 206 | 131 / 206 | 118 / 206 |

**Pourquoi** : la mesure compare les défauts connus aux tuiles sans annotation du même scan.
Retirer des négatifs les cases qui ressemblent à des défauts rend le classifieur plus
indulgent envers ces surfaces : il signale davantage de tuiles sans annotation, et à part de
tuiles signalées égale il lui reste moins de place pour les défauts connus. Le nettoyage ne
peut améliorer que ce qu'on ne sait pas mesurer ici, à savoir les défauts non annotés.

**Conclusion** : non retenu. Sans expert, on ne peut pas savoir si le classifieur nettoyé
trouve plus de vrais défauts non annotés ; sur ce qu'on peut mesurer, il fait moins bien. Le
réglage de référence reste le classifieur linéaire, pondération par défaut, appris sur tous les
types, sans nettoyage (`probe-dinov2-s14-tous`).

## 2026-12-21 — Modèle final et outil `defects-detect`

**Modèle final** (`data/processed/models/defauts`, code `b7fb2dd`) : le classifieur de
référence (`probe-dinov2-s14-tous`), appris cette fois sur tous les lots : 269 défauts, 9
panneaux, 258 265 cases de défaut et 101 432 cases sans annotation. Il n'a pas de mesure
propre, puisqu'il a vu tous les panneaux annotés ; la performance à citer est celle de la
validation croisée (164 / 206 par tuile, 138 / 206 au bon endroit, pour 5 % de tuiles sans
annotation signalées).

**Premiers passages de l'outil** (`specs/006-outil-detection`), part de surface signalée 1 % :

| Scan | Panneau vu à l'apprentissage | Zones | Durée | Observation |
|---|---|---|---|---|
| `20251015/C_6.raw` | non | 751 | 1 min 3 s | zones concentrées sur une bande de la pièce : un grand amas et des taches isolées |
| `20251015/C_3.raw` | oui | 530 | — | les zones recouvrent 27 des 31 défauts annotés (résultat optimiste : panneau vu) |

Deux exécutions sur `C_6` donnent des fichiers identiques. À 5 %, `C_6` donne 3 359 zones.

**Limite constatée** : beaucoup de zones sont minuscules (407 des 751 zones de `C_6` ne font
qu'une case de 32 px). La liste est classée, donc les premières lignes sont les plus utiles,
mais sa longueur la rend difficile à parcourir en entier. Piste : fusionner les zones proches
ou fixer une taille minimale.

## 2026-12-21 — Une liste de zones lisible (`specs/007-zones-lisibles`)

L'outil regroupe désormais en une zone les cases signalées distantes d'au plus 128 px, et ne
liste pas les zones de moins de 2 cases. Sur `20251015/C_6.raw`, à 1 % de surface signalée :

| Regroupement, taille minimale | Zones listées | Cases signalées non listées |
|---|---|---|
| aucun (006) | 751 | 0 |
| 64 px, 2 cases | 205 | 143 sur 6 300 (2,3 %) |
| **128 px, 2 cases (retenu)** | **119** | **75 (1,2 %)** |
| 128 px, 4 cases | 64 | 205 (3,3 %) |
| 64 px, 4 cases | 99 | 387 (6,1 %) |

Dans tous les cas, les dix premières zones de l'ancienne liste restent recouvertes par les dix
premières de la nouvelle. Le seuil et la surface signalée ne changent pas ; les cases non
listées restent en rouge sur la carte et sont décomptées dans le résumé.

Limite : les réglages ont été choisis sur un seul scan. La plus grande zone y fait
2 176 x 5 632 px : un grand amas devient une seule ligne de la liste.
