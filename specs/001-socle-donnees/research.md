# Research: Socle de données

Constats mesurés sur `data/raw` le 2026-12-20 (lecture des en-têtes, comparaison de versions
réduites au 1/16, contrôle visuel de trois planches). Les décisions en découlent.

## R1. Nature des images

**Constats**

- Tous les scans font 16 384 px sur l'axe court et 35 000 à 60 000 px sur l'axe de balayage,
  en niveaux de gris 8 bits. Les variantes gamma sont enregistrées en RVB.
- `.raw` : octets bruts, sans en-tête, largeur 16 384 (taille du fichier = 16 384 x hauteur).
- `.bmp` : 8 bits, données à l'octet 1078, lignes stockées de bas en haut ; contenu identique
  au `.raw` (vérifié ligne à ligne sur `C_1`).
- `.tiff` : non compressé, données contiguës à l'octet 8, identique au `.raw` (vérifié sur `C_1`).
- Session `20251006` : uniquement `jpg` et `png`. Session `20251015` : `raw` / `bmp` / `tiff`
  pour 7 panneaux ; `F_3` n'existe qu'en `bmp` (téléchargement tronqué).

**Decision** : lecture par fenêtres via projection mémoire pour `raw` et `bmp` ; décodage
complet par Pillow pour `png`, `jpg`, `tiff`. Ordre de préférence de l'image de référence :
`raw` > `bmp` > `tiff` > `png` > `jpg`, et non-gamma avant gamma.

**Rationale** : `raw` et `bmp` se lisent sans rien charger. `png` et `jpg` ne permettent pas
de lecture partielle ; leur décodage complet pèse au plus 0,98 Go en niveaux de gris, ce qui
est la « nécessité démontrée » exigée par le principe V.

**Alternatives considered** : `pyvips` (lecture en flux de tous les formats, mais dépendance
native supplémentaire pour un gain nul sur 24 Go de mémoire) ; conversion préalable de tout en
`raw` dans `data/processed` (double le volume disque sans besoin actuel).

## R2. Un nom de fichier n'identifie pas un scan

**Constats** (corrélation des textures après retrait du profil de colonnes, meilleure des
8 orientations ; 1,0 = même scan)

| Paire | Score | Lecture |
|---|---|---|
| `20251015/C_1.raw` / `.png` / `.jpg` | 0,995 à 0,998 | même scan |
| `20251015/C_3.raw` / `experimentation/C_3__.png` | 0,994 (tourné) | même scan |
| `20251015/F_1.jpg` / `experimentation/F_1.jpg` | 1,000 (tourné) | même scan |
| `20251006/C_2.jpg` / `20251015/C_2-gamma-2.png` | 0,927 | même scan, variante gamma |
| `20251015/C_3.raw` / `20251015/C_3.jpg` | 0,19 | scans différents |
| `20251015/F_1.raw` / `20251015/F_1.jpg` | 0,09 | scans différents (trou décalé) |
| `20251015/C_5.raw` / `C_5A.jpg` / `C_5B.jpg` | 0,12 à 0,56 | trois scans différents |
| `20251015/C_4.raw` / `C_4A.jpg` / `C_4B.jpg` | 0,38 à 0,77 | différents (confirmé à l'œil) |
| `20251015/F_2.raw` / `F_2.jpg` | 0,66 | indéterminé |

- Les suffixes `A` / `B` ne sont pas des moitiés : mêmes dimensions que le scan de base, contenu
  décalé ou retourné.
- Les variantes gamma sont tournées d'un quart de tour, dans un sens qui varie d'un fichier à
  l'autre (parfois avec un retournement).
- `20251015/F_1_MeasuringTape.jpg` est une image de calibration (règle graduée sur la pièce).

**Decision** : introduire l'entité **acquisition**. Deux images appartiennent à la même
acquisition seulement si leur score de contenu atteint un seuil haut (0,90 par défaut) avec une
marge nette sur la deuxième orientation (0,05). L'orientation retenue est celle du meilleur
score. Tout le reste, y compris les cas intermédiaires, donne des acquisitions distinctes.
Le panneau, lui, se déduit du nom (`C_1`, `F_3`…), toutes sessions confondues.

**Rationale** : l'erreur dangereuse est de fusionner deux scans différents, car les annotations
de l'un tomberaient au mauvais endroit sur l'autre. Séparer à tort ne coûte que des annotations
non partagées. Le découpage en lots reste sûr dans les deux cas, puisqu'il se fait par panneau.

**Alternatives considered** : regrouper par nom de fichier (faux, voir tableau) ; recaler les
scans décalés pour reporter les annotations (complexe, incertain, hors périmètre).

**Résultat après implémentation** (profil pris le long de l'axe de balayage, correction gamma
annulée par mise au carré avant comparaison) :

- même scan : 0,91 à 1,00 sur les 23 images rattachées (formats sans perte 1,00 ; le minimum,
  0,91, est une variante gamma de `C_6`) ;
- scans différents, sur les paires examinées (`C_1`, `C_4`, `C_5`, `C_6`, `F_1`) : au plus 0,77
  (`C_4.raw` contre `C_4B.jpg`) ;
- deuxième orientation, sur ces mêmes paires rattachées : sous 0,32, donc sans ambiguïté ;
- sans annulation du gamma, les variantes gamma tombaient entre 0,85 et 0,93, à cheval sur le seuil.

Constats supplémentaires : `C_5.raw`, `C_5.bmp` et `C_5.tiff` sont trois scans différents (de même
pour `C_6`) ; `C_4.bmp` et `C_4.tiff` sont le scan de `C_4A.jpg`, pas celui de `C_4.raw`. Les
variantes gamma de `C_6` (0,89 et 0,91) restent à la limite du seuil. Contrôle visuel fait sur
22 défauts de `C_1-03`, `C_3-02`, `C_5-05` et `F_1-03` : tous les contours tombent sur le défaut.

**Limite connue** : des scores intermédiaires (0,5 à 0,77) existent entre fichiers du même
panneau. Ils peuvent venir du même scan retraité autrement ; ils sont séparés par prudence.

## R3. Annotations

**Constats**

- 18 fichiers JSON X-AnyLabeling ; `imagePath` désigne l'image annotée, dans le même dossier.
- 326 formes : `corrosion` 253, `dark_spots` 29, `scratch` 21, `pit_corrosion` 10,
  `abrasion` 8, `indent` 3, `unknown` 2. Types : rectangle, polygone, ligne brisée.
- Le même scan est parfois annoté deux fois : `20251015/F_1.json` (26 formes) et
  `experimentation/F_1.json` (63 formes) portent sur la même acquisition.
- `experimentation/C_3-gamma_2.json` est la copie exacte de `20251015/C_3-gamma_2.json`.

**Decision** : un jeu principal par acquisition = le fichier qui contient le plus de formes ;
à égalité, celui du dossier `experimentation`, puis l'ordre alphabétique du chemin. Si deux
fichiers de la même acquisition diffèrent, l'acquisition est signalée
`annotation_incomplete_possible`. Les points sont transformés vers le repère de l'image de
référence par la transformation d'orientation trouvée en R2.

**Rationale** : règle simple, déterministe, et le fichier le plus riche est ici toujours la
ré-annotation la plus récente.

**Alternatives considered** : fusionner les deux jeux (doublons à dédupliquer, sans vérité
terrain pour trancher).

## R4. Taille des tuiles

**Constats** : plus grande dimension des défauts, en pixels : médiane 154, 90e centile 1 325,
maximum 4 529 ; 43 défauts sur 326 dépassent 1 024 px.

**Decision** : tuiles de 1 024 px, recouvrement de 256 px, tous deux paramétrables. Un défaut
est rattaché à chaque tuile qu'il touche, avec sa boîte englobante rognée à la tuile.

**Rationale** : 87 % des défauts tiennent dans une tuile ; le recouvrement évite qu'un petit
défaut soit systématiquement coupé en bord de tuile. Environ 900 tuiles par scan.

**Alternatives considered** : 512 px (quatre fois plus de tuiles, grands défauts morcelés) ;
2 048 px (peu de tuiles saines distinctes, défauts minuscules dans la tuile).

## R5. Pièce ou fond

**Constats** : les scans comportent de larges bandes noires (fond, hors pièce) et des zones
saturées. Minimum 0, moyenne 47 sur `C_1`.

**Decision** : une tuile est `hors_piece` si moins de 5 % de ses pixels dépassent le niveau 16.
Les deux seuils sont paramétrables et consignés dans le rapport.

**Rationale** : critère simple annoncé dans la spécification ; il écarte le fond noir sans
prétendre détourer la pièce. Une tuile qui porte un défaut annoté n'est jamais `hors_piece`.

## R6. Découpage en lots

**Constats** : 10 panneaux (`C_1` à `C_6`, `F_1` à `F_3`, `T1_1`), corrosion très inégalement
répartie.

**Decision** : 5 lots par défaut. Affectation gloutonne déterministe : panneaux triés par
nombre de défauts de corrosion décroissant puis par nom, chacun placé dans le lot qui en a le
moins (à égalité, le lot de plus petit numéro). Identifiant = 12 premiers caractères du
SHA-256 du contenu canonique. Fichier écrit dans `splits/` à la racine du dépôt, donc
versionné par git (il ne contient que des noms de panneaux), les anciens étant conservés.

**Rationale** : sans aléa, donc reproductible ; équilibre la classe prioritaire ; respecte le
principe II (« fichier versionné ») alors que `data/` est exclu de git.

**Alternatives considered** : tirage aléatoire avec graine (moins lisible, équilibre non
garanti avec 10 panneaux) ; écrire le découpage dans `data/processed` (non versionné).

## R7. Outillage

**Decision** : `numpy` et `pillow` comme seules dépendances ; interface en ligne de commande
avec `argparse` ; sorties en JSON et CSV ; versions réduites mises en cache dans
`data/processed/cache`.

**Rationale** : le décodage des grands `png` pour produire les versions réduites prend
plusieurs minutes ; le cache tient l'objectif de 30 minutes dès la deuxième exécution. JSON et
CSV se relisent sans outil.

**Alternatives considered** : `pandas` / Parquet (inutile pour quelques dizaines de milliers
de lignes) ; `typer` / `click` (dépendance sans apport ici).
