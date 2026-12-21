# Feature Specification: Outil de détection de défauts sur un scan

**Feature Branch**: `006-outil-detection`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Construire l'outil final : une commande qui prend n'importe quel scan, annoté ou non, et rend une carte des zones suspectes avec une liste classée. Le modèle est appris sur toutes les données disponibles. Faire avec ce qu'on a ; trouver les défauts sans distinguer leur type."

## Contexte

Les expériences ont retenu un détecteur simple : descriptions DINOv2 des tuiles, classifieur
linéaire appris sur les défauts annotés, tous types confondus. Il a été mesuré en validation
croisée par panneau (journal des expériences). Jusqu'ici il n'existe que sous forme de scripts
d'expérience, chacun appris en laissant un lot de côté. Cette fonctionnalité en fait un outil :
un modèle unique, appris sur tout, applicable à un scan quelconque.

## User Scenarios & Testing *(mandatory)*

L'utilisateur est la personne qui veut inspecter un scan (« l'inspecteur »).

### User Story 1 - Obtenir la carte des zones suspectes d'un scan (Priority: P1)

L'inspecteur désigne un fichier de scan. Il obtient une image du scan où les zones suspectes
sont mises en évidence, et une liste de ces zones classées de la plus suspecte à la moins
suspecte, avec leur position et leur taille.

**Why this priority**: c'est l'usage final ; tout le reste du projet y mène.

**Independent Test**: lancer l'outil sur un scan jamais annoté et vérifier qu'il produit une
carte, une liste classée dont les positions sont dans l'image, et un résumé.

**Acceptance Scenarios**:

1. **Given** un scan dans un format pris en charge, **When** l'outil est lancé, **Then** il
   produit une image de carte, une liste de zones et un résumé, sans modifier le scan.
2. **Given** le résultat, **When** l'inspecteur lit la liste, **Then** chaque zone a un rang,
   une position et une taille dans le repère du scan, et un score, la première étant la plus
   suspecte.
3. **Given** une zone de la liste, **When** l'inspecteur la cherche sur la carte, **Then** elle
   y est visible au même endroit, avec son rang.
4. **Given** un scan dont une partie est hors de la pièce (fond), **When** l'outil est lancé,
   **Then** cette partie n'est jamais signalée.
5. **Given** le même scan et le même modèle, **When** l'outil est lancé deux fois, **Then** les
   résultats sont identiques.

---

### User Story 2 - Choisir combien de surface regarder (Priority: P2)

L'inspecteur règle la part de la surface de la pièce que l'outil signale. Par défaut une petite
part ; il peut l'augmenter pour en voir plus, au prix de plus de zones à regarder.

**Why this priority**: sans expert, il n'existe pas de seuil « juste » ; l'inspecteur choisit
sa charge de travail.

**Independent Test**: lancer l'outil avec deux réglages et vérifier que le plus large signale
au moins autant de surface, et contient toutes les zones du plus strict.

**Acceptance Scenarios**:

1. **Given** deux réglages, **When** l'outil est lancé avec chacun, **Then** la surface signalée
   par le réglage le plus large contient celle du plus strict.
2. **Given** un réglage, **When** l'inspecteur lit le résumé, **Then** il y trouve la part de
   surface demandée, la part réellement signalée et le nombre de zones.

---

### User Story 3 - Préparer le modèle à partir des données disponibles (Priority: P3)

L'expérimentateur produit le modèle unique utilisé par l'outil, appris sur tous les défauts
annotés de tous les panneaux. Le modèle garde la trace de ce qui l'a produit.

**Why this priority**: nécessaire à l'outil, mais fait une fois.

**Independent Test**: produire le modèle, puis vérifier qu'il indique le nombre de défauts et
de panneaux utilisés, les réglages et la version du code.

**Acceptance Scenarios**:

1. **Given** le socle de données et les descriptions en cache, **When** le modèle est produit,
   **Then** il est appris sur tous les panneaux et tous les types de défauts annotés.
2. **Given** un modèle, **When** l'inspecteur lance l'outil, **Then** le résumé rappelle quel
   modèle a servi et sur quoi il a été appris.
3. **Given** aucun modèle, **When** l'outil est lancé, **Then** il s'arrête en disant comment
   en produire un.

---

### Edge Cases

- Le fichier n'existe pas, est illisible ou tronqué : arrêt avec un message clair, rien n'est
  produit.
- Le scan est plus petit qu'une tuile : arrêt avec un message clair.
- Le scan est entièrement hors pièce (noir) : aucune zone, et le résumé le dit.
- Le scan fait partie des données d'apprentissage : l'outil fonctionne, mais le résumé prévient
  que le modèle a déjà vu ce panneau et que le résultat y est optimiste.
- Un résultat existe déjà pour ce scan : il est remplacé, puisqu'il se régénère à l'identique.
- La part de surface demandée est telle qu'aucune case n'est signalée : aucune zone, sans
  erreur.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: L'outil MUST accepter en entrée un fichier de scan dans l'un des formats déjà
  pris en charge par le socle de données, qu'il soit annoté ou non, connu du catalogue ou non.
- **FR-002**: L'outil MUST produire une image de carte du scan où les zones signalées sont
  visibles et numérotées par leur rang.
- **FR-003**: L'outil MUST produire une liste des zones signalées, classée par score
  décroissant, avec pour chacune son rang, sa boîte dans le repère du scan, sa surface et son
  score.
- **FR-004**: L'outil MUST produire un résumé : modèle utilisé, réglage, part de surface
  demandée et signalée, nombre de zones, avertissements.
- **FR-005**: L'outil MUST NOT signaler les parties du scan situées hors de la pièce.
- **FR-006**: L'inspecteur MUST pouvoir régler la part de la surface de la pièce à signaler ;
  une part plus grande MUST signaler une surface qui contient celle d'une part plus petite.
- **FR-007**: L'outil MUST NOT modifier le scan ni rien écrire dans les données brutes.
- **FR-008**: Deux exécutions sur le même scan avec le même modèle et le même réglage MUST
  donner des résultats identiques.
- **FR-009**: Le modèle MUST être appris sur tous les panneaux et tous les types de défauts
  annotés, et MUST enregistrer ses réglages, la version du code, et le nombre de défauts et de
  panneaux utilisés.
- **FR-010**: L'outil MUST prévenir quand le scan appartient à un panneau utilisé pour
  l'apprentissage.
- **FR-011**: L'outil MUST rappeler dans le résumé ce que ses résultats valent : zones
  suspectes à regarder, pas défauts certifiés, avec la performance mesurée en validation
  croisée.
- **FR-012**: L'outil MUST NOT distinguer de types de défauts.

### Key Entities

- **Modèle** : le détecteur appris sur toutes les données, avec la trace de sa production.
- **Carte de réponse** : pour chaque petite case du scan, la force de la réaction du modèle.
- **Zone signalée** : un ensemble de cases voisines dont la réaction dépasse le seuil ; a un
  rang, une boîte, une surface, un score.
- **Réglage** : la part de la surface de la pièce à signaler.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sur un scan jamais annoté, l'outil produit carte, liste et résumé en moins de
  5 minutes sur le poste de travail de référence.
- **SC-002**: 100 % des zones de la liste ont une boîte entièrement dans l'image et hors des
  parties sans pièce.
- **SC-003**: Deux exécutions donnent des fichiers de liste et de résumé identiques.
- **SC-004**: Avec deux réglages, la surface signalée par le plus large contient celle du plus
  strict.
- **SC-005**: Sur un scan annoté, les zones signalées recouvrent une majorité des défauts
  annotés au réglage par défaut (contrôle de cohérence, le modèle ayant vu ce panneau).
- **SC-006**: Après une exécution, les données brutes sont strictement inchangées.

## Assumptions

- Le réglage est une part de surface, pas un seuil absolu : sans expert, on ne sait pas dire
  à partir de quel score une zone « est » un défaut. Conséquence assumée : l'outil signale
  toujours quelque chose, même sur une pièce saine ; le résumé le rappelle.
- Part signalée par défaut : 1 % de la surface de la pièce.
- Les zones sont des groupes de cases voisines ; elles n'épousent pas le contour exact des
  défauts.
- La performance annoncée est celle mesurée en validation croisée par panneau, sur des modèles
  appris sans le panneau testé. Le modèle final, appris sur tout, n'a pas de mesure propre.
- L'outil a besoin des composants d'apprentissage automatique (groupe de dépendances `ml`) et du
  modèle de description, téléchargé une fois.
- Les scans d'entrée ont la même nature que ceux du projet (niveaux de gris, même capteur).
