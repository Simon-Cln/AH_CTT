# Research: Outil de détection

## R1. Quel détecteur

**Decision** : le classifieur linéaire sur descripteurs DINOv2 (`vit_small_patch14_dinov2`,
tuiles de 1 024 px ramenées à 448 px, cases de 32 px), appris sur tous les types de défauts
avec un poids égal par défaut, sans nettoyage des négatifs.

**Rationale** : c'est le réglage de référence du journal (`probe-dinov2-s14-tous`). La tête de
segmentation, la résolution fine et le nettoyage des négatifs n'ont pas fait mieux ; le plus
simple est retenu (principe V). Mesure en validation croisée par panneau : 164 défauts connus
sur 206 retrouvés par tuile et 138 au bon endroit, pour 5 % de tuiles sans annotation signalées.

## R2. Modèle final

**Decision** : `probe_dino.py --final <nom>` apprend le même classifieur sur tous les lots et
écrit `model.npz` (poids et biais, appliqués aux descripteurs bruts) et `model.json` (modèle de
description, tailles, réglages, version du code, nombre de défauts et panneaux, rappel de la
mesure en validation croisée).

**Rationale** : un classifieur linéaire s'applique avec `numpy` seul ; l'outil n'a besoin de
`torch` que pour décrire les tuiles. Le modèle final n'a pas de mesure propre : on ne peut pas
l'évaluer sur des panneaux qu'il a vus.

## R3. Réglage par part de surface

**Decision** : l'outil signale les cases dont la réponse dépasse le seuil qui laisse passer la
part demandée des cases situées sur la pièce (1 % par défaut). Le seuil est la valeur de rang
correspondant ; les ex æquo du seuil ne sont pas signalés.

**Rationale** : sans expert, aucun score absolu ne veut dire « défaut ». La part de surface est
un réglage que l'inspecteur comprend (sa charge de travail), et elle est cohérente avec la façon
dont le détecteur a été mesuré. Une part plus grande donne un seuil plus bas, donc une surface
qui contient la précédente.

**Limite assumée** : l'outil signale toujours quelque chose, même sur une pièce sans défaut.

**Alternatives considered** : seuil absolu sur la réponse (non calibrable sans expert, et
l'échelle change d'un modèle à l'autre).

## R4. Hors pièce

**Decision** : une case est hors pièce si moins de la moitié de ses pixels dépassent le niveau
de fond (16, comme le socle). Les cases hors pièce n'ont pas de réponse et ne comptent pas dans
la surface.

**Rationale** : le socle écarte les tuiles entièrement hors pièce ; à l'échelle de la case, on
évite aussi de signaler le fond noir en bord de pièce.

## R5. Zones

**Decision** : les cases signalées qui se touchent par un côté forment une zone. Chaque zone a
sa boîte englobante en pixels du scan, sa surface, son score (réponse maximale) et sa réponse
moyenne. Les zones sont classées par score décroissant, puis par position.

**Rationale** : simple, sans dépendance, déterministe. Les zones n'épousent pas le contour
exact des défauts ; elles disent où regarder.

## R6. Carte de réponse et recouvrement

**Decision** : mêmes tuiles que le socle (1 024 px, recouvrement de 256 px). Là où deux tuiles
se recouvrent, la case garde la réponse la plus forte.

## R7. Tests sans modèle lourd

**Decision** : le descripteur est un paramètre de la fonction de détection. Les tests rapides
passent un descripteur factice (moyenne et contraste de chaque case) et un modèle à deux poids ;
ils vérifient toute la chaîne sans `torch`. Un test `slow` lance la vraie commande.
