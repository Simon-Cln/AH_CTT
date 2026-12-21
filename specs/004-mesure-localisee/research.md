# Research: Mesure localisée

## R1. Forme des réactions

**Decision** : un CSV `tile_id,x,y,score`, une ligne par réaction, `x` et `y` en pixels dans le
repère de la tuile (`0 <= x <= taille`, `0 <= y <= taille`). Nombre de lignes par tuile libre,
zéro compris.

**Rationale** : indépendant de la méthode (cases d'une grille, pics d'une carte, boîtes
réduites à leur centre) ; lisible ; cohérent avec le CSV des scores.

**Alternatives considered** : carte dense de scores par tuile (volumineuse, format binaire,
résolution propre à chaque méthode) ; boîtes de détection (suppose un détecteur d'objets).

## R2. Une seule échelle de scores pour la mesure localisée

**Decision** : la mesure localisée n'utilise que les scores des réactions. Le score d'une tuile
y vaut le plus haut score de ses réactions (`-inf` sans réaction) ; les seuils par scan sont
recalculés sur les tuiles saines avec ce score, par la règle de 002 R1.

**Rationale** : le score par tuile d'un détecteur peut être une moyenne de plusieurs réponses,
sur une autre échelle que ses réactions ; comparer une réaction au seuil du score par tuile
n'aurait pas de sens. Avec une seule échelle, le taux de fausses alarmes de la mesure localisée
est exact et comparable à celui de la mesure par tuile.

## R3. Défaut retrouvé

**Decision** : la réaction est ramenée au repère du scan (`x_scan = x_tuile + x`). Le défaut est
retrouvé si une réaction de son scan, de score `>` seuil du scan, vérifie
`x0 - tol <= x_scan <= x1 + tol` et `y0 - tol <= y_scan <= y1 + tol`, avec la boîte du défaut
dans `annotations.json`. Tolérance par défaut : 32 px.

**Rationale** : passer par le repère du scan règle naturellement les défauts à cheval sur
plusieurs tuiles et le recouvrement des tuiles. 32 px correspond à une case de description à la
résolution de base (1 024 px / 32 cases) : un centre de case voisin d'un petit défaut reste
accepté.

**Alternatives considered** : exiger la réaction à l'intérieur du polygone (les rectangles n'ont
pas de contour précis, et 144 défauts sur 269 sont des rectangles ou des lignes) ; rattacher par
tuile via `tile_defects.csv` (rate les réactions venues de la tuile voisine).

## R4. Réactions ignorées

**Decision** : les réactions sur des tuiles non vérifiées ou hors pièce sont ignorées, ainsi
que celles des scans non mesurables. Elles ne provoquent pas de refus.

**Rationale** : un détecteur peut produire des réactions pour toutes les tuiles qu'il a notées ;
seules celles des tuiles mesurées comptent.

## R5. Export par le classifieur supervisé

**Decision** : `probe_dino.py` écrit `points.csv` avec, pour chaque tuile, ses 10 cases de plus
forte réponse : centre de la case et réponse du classifieur. Le nombre est consigné dans les
paramètres déclarés.

**Rationale** : ce sont les cases qui font le score de la tuile (moyenne du 1 % le plus fort à
la résolution de base) ; 10 par tuile donne environ 136 000 lignes.
