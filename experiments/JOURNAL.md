# Journal des expériences

Toutes les mesures suivent le protocole de `specs/002-protocole-evaluation` sur le découpage
`15ec7bc4d0fb` (5 lots, par panneau entier). Mesure principale : part des 206 défauts de
corrosion (7 panneaux) retrouvés à 1 % et 5 % de fausses alarmes sur les tuiles saines.
Les résultats détaillés sont dans `data/processed/evaluations/` (hors git).

| Date | Méthode | Code | À 1 % | À 5 % | Séparation globale (corrosion, par lot) |
|---|---|---|---|---|---|
| 2026-12-20 | `random` (graine 0) | `8bc18f3` | 11 / 206 (5,3 %) | 28 / 206 (13,6 %) | 0,45 à 0,57 |
| 2026-12-20 | `pixels` (taches sombres) | `8bc18f3` | 0 / 206 (0,0 %) | 13 / 206 (6,3 %) | 0,61 à 0,84 |
| 2026-12-21 | `knn-dinov2-s14` | `6b69ba4` | 2 / 206 (1,0 %) | 18 / 206 (8,7 %) | 0,44 à 0,59 |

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
