# Spécification : refonte du site d'inspection autour du ressuage

**Dossier** : `specs/009-refonte-ressuage` · **Créée le** : 2026-12-21 · **État** : réalisée
**Demande** : « site trop simple, police et style déjà vus, pas d'idée originale ; le site doit
être très stylisé ; s'inspirer de sites reconnus et lire leur code ».

## Idée directrice

Le contrôle par ressuage est une vraie méthode d'inspection des pièces d'aéronef : on applique un
pénétrant rouge, on essuie, on pulvérise un révélateur blanc, et le rouge ressort des défauts en
taches qui s'étalent. Le site montre le travail du détecteur de cette façon. Le fond clair et la
couleur unique demandés ont ainsi une raison d'être : craie du révélateur, rouge du pénétrant.

## Parcours

### 1. Entrer (priorité 1)
Un compteur ouvre la page en montant jusqu'au nombre de scans, puis la planche se découvre :
titre au pochoir, une tache rouge, les panneaux marqués comme des tôles, leurs scans en bandes.

*Critère* : la page d'accueil est lisible en moins de 2 s après l'arrivée des scans ; avec la
préférence « réduire les animations », elle s'affiche d'un coup.

### 2. Voir le contrôle se faire (priorité 1)
Pendant l'analyse, un trait rouge parcourt la pièce et dépose le révélateur ; derrière lui, le
rouge ressort là où le détecteur réagit, en taches qui grandissent. Sous la pièce, le tracé de
la réponse se dessine comme sur un enregistreur.

*Critère* : les taches sont un champ continu ; changer la part signalée les fait grandir ou se
rétracter sans saut. Une case signalée est toujours tachée en son centre.

### 3. Examiner comme un contrôleur (priorité 2)
Les zones sont entourées au crayon gras et numérotées au pochoir. La liste des zones est une
planche contact : chaque zone y est montrée par un extrait de la surface réelle. Une lampe
rasante suit le curseur et fait ressortir le relief. Une ronde d'inspection passe seule d'une
zone à la suivante.

*Critère* : les zones, leur nombre et leurs mesures restent exactement ceux de `defects-detect`.

## Exigences

- **EF-001** Aucune ressource hors de `127.0.0.1` ; polices embarquées, sous licence libre.
- **EF-002** Une seule couleur vive, le rouge pénétrant, réservée à ce que le détecteur signale.
- **EF-003** Les taches sont présentées comme un dessin des cases signalées, et le site le dit ;
  les zones et les mesures restent exactes.
- **EF-004** Le serveur fournit un extrait d'image d'une boîte donnée, lu dans le niveau réduit
  adapté, sans rien écrire dans les données brutes.
- **EF-005** Tout reste utilisable au clavier ; la préférence « réduire les animations » est
  respectée.
- **EF-006** Le vocabulaire du cadre reste en vigueur : zones « suspectes », jamais de type de
  défaut, jamais « fausse alarme » ni « tuile saine ».

## Hors périmètre (idées gardées pour plus tard)

Relief en trois dimensions, son, pied à coulisse de mesure, fiche de contrôle exportable en PDF,
zoom continu depuis le plan de l'appareil, rejouer l'analyse en glissant sur la règle.

## Deuxième passe

### 4. Comparer avec l'annotateur (priorité 1)
Les formes tracées par l'annotateur s'affichent à la craie (blanc), le détecteur reste en rouge.
Deux façons de comparer : superposées, ou en rideau — un séparateur que l'on tire, annotateur à
gauche, détecteur à droite. Le volet donne le nombre d'annotations du scan qu'une zone recoupe.

*Critères* : le type de défaut n'est jamais affiché ni transmis ; le compte est donné avec la
mise en garde « l'annotateur n'a marqué que les plus gros défauts : une zone sans annotation
n'est pas une erreur » ; ce compte n'est pas une mesure de performance (la référence reste la
validation croisée), et l'avertissement « panneau vu à l'apprentissage » reste affiché.

### 5. Cadre du site
Un en-tête fin et fixe (marque, sections, état du détecteur) qui s'efface en descendant ; un
pied de page plein écran, inversé : bandeau défilant des panneaux, méthode, clavier, données,
mot géant.

### Idées réalisées dans cette passe
Pied à coulisse (cote en pixels du scan), relecture du balayage en tirant sur la règle,
crépitement dont la densité suit les réactions, ronde par le plus proche voisin avec son chemin.

### Idées non réalisées
- **Des hélicoptères aux défauts** : il faudrait un plan de l'appareil et la position de chaque
  panneau dessus ; ces informations ne sont pas dans les données.
- **Relief en trois dimensions** : reporté.
- **Cote en millimètres** : l'échelle du scan (mm par pixel) n'est pas connue.
