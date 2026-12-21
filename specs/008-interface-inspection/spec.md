# Feature Specification: Interface d'inspection des scans

**Feature Branch**: `008-interface-inspection`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Un vrai site web, en local, pour moi seul, calcul en local. Poussé, avec des animations du niveau des meilleurs sites (type Awwwards), pas générique. Pour le rendu des défauts, pas un simple chargement puis affichage : une vraie continuité, un design très pensé, sobre, clair, avec une seule couleur qui porte l'identité, des animations et des idées qui ne sont pas classiques."

## Contexte

L'outil de détection (006, 007) produit pour un scan une carte, une liste de zones classées et
un résumé, en ligne de commande. Cette fonctionnalité lui donne une interface : un site web qui
tourne sur le poste de l'utilisateur, sans rien envoyer ailleurs.

L'exigence centrale est la continuité : entre le moment où l'on choisit un scan et celui où
l'on examine un défaut, l'écran ne doit jamais se couper, ni afficher une attente vide suivie
d'un résultat qui apparaît d'un coup. Ce que l'on voit doit être le travail lui-même en train
de se faire, puis se transformer en ce que l'on explore.

## User Scenarios & Testing *(mandatory)*

L'utilisateur est la personne qui inspecte les scans (« l'inspecteur »). Il est seul à s'en
servir, sur son poste.

### User Story 1 - Voir un scan s'analyser sans rupture (Priority: P1)

L'inspecteur choisit un scan. La pièce apparaît et se parcourt immédiatement. L'analyse
progresse sous ses yeux : les régions déjà analysées se distinguent de celles qui restent, et
les réactions du détecteur apparaissent au fur et à mesure, là où elles sont. Quand l'analyse
se termine, ces réactions se rassemblent en zones numérotées, sans changement d'écran.

**Why this priority**: c'est la demande explicite ; une interface « attente puis résultat »
serait un échec même si tout le reste fonctionnait.

**Independent Test**: lancer l'analyse d'un scan et vérifier qu'à aucun moment l'écran n'est
vide, figé ou remplacé d'un bloc, et que la pièce reste manipulable pendant le calcul.

**Acceptance Scenarios**:

1. **Given** la liste des scans disponibles, **When** l'inspecteur en choisit un, **Then** la
   pièce est visible et manipulable en moins de deux secondes, avant toute analyse.
2. **Given** une analyse en cours, **When** l'inspecteur regarde la pièce, **Then** il voit en
   permanence où en est l'analyse sur la pièce elle-même, et les réactions déjà trouvées.
3. **Given** une analyse en cours, **When** l'inspecteur zoome ou se déplace, **Then** la
   navigation reste fluide et l'analyse continue.
4. **Given** la fin de l'analyse, **When** les zones sont formées, **Then** le passage des
   réactions aux zones numérotées est une transformation visible, pas un remplacement.
5. **Given** un scan déjà analysé, **When** l'inspecteur le rouvre, **Then** il retrouve son
   résultat sans nouveau calcul, avec la même continuité d'apparition.

---

### User Story 2 - Aller d'une zone à l'autre (Priority: P2)

L'inspecteur dispose de la liste des zones, de la plus suspecte à la moins suspecte. En
choisissant une zone, la vue s'y rend par un déplacement continu qui lui fait comprendre où
elle se trouve sur la pièce. Il peut passer à la suivante, revenir à la vue d'ensemble, et voit
toujours où il est.

**Why this priority**: c'est l'usage une fois l'analyse faite ; il dépend de la story 1.

**Independent Test**: sur un scan analysé, parcourir cinq zones au clavier puis à la souris et
vérifier qu'à chaque fois la vue arrive sur la bonne zone, et qu'un repère d'ensemble indique
la position.

**Acceptance Scenarios**:

1. **Given** la liste des zones, **When** l'inspecteur en choisit une, **Then** la vue s'y rend
   par un déplacement continu et la zone est mise en évidence à l'arrivée.
2. **Given** une zone affichée, **When** l'inspecteur demande la suivante ou la précédente,
   **Then** la vue y va directement, dans l'ordre de la liste.
3. **Given** une vue rapprochée, **When** l'inspecteur regarde le repère d'ensemble, **Then** il
   voit quelle partie de la pièce est à l'écran.
4. **Given** une zone affichée, **When** l'inspecteur la lit, **Then** il en voit le rang, la
   position, la taille et le score, et peut masquer les marques pour voir la surface nue.
5. **Given** n'importe quelle vue, **When** l'inspecteur demande la vue d'ensemble, **Then** il
   y revient par un déplacement continu.

---

### User Story 3 - Régler ce que l'on regarde (Priority: P3)

L'inspecteur règle la part de surface signalée. Le résultat se met à jour pendant qu'il règle,
sans relancer l'analyse : des zones apparaissent, grandissent, se rejoignent ou disparaissent
de façon lisible.

**Why this priority**: sans expert, c'est à l'inspecteur de choisir sa charge de travail ; mais
l'interface est utile sans ce réglage.

**Independent Test**: faire varier le réglage d'un extrême à l'autre et vérifier que l'affichage
suit sans nouveau calcul d'analyse et que le nombre de zones affiché correspond à la liste.

**Acceptance Scenarios**:

1. **Given** un scan analysé, **When** l'inspecteur déplace le réglage, **Then** les zones et la
   liste se mettent à jour pendant le geste, sans relancer l'analyse.
2. **Given** un réglage plus large, **When** l'inspecteur compare, **Then** ce qui était signalé
   l'est toujours.
3. **Given** un réglage, **When** l'inspecteur lit les chiffres, **Then** il voit la part de
   surface signalée et le nombre de zones.

---

### User Story 4 - Savoir ce que valent les résultats (Priority: P4)

L'interface dit, sans jargon et sans les cacher, les limites de ce qu'elle montre : zones
suspectes et non défauts certifiés, l'outil signale toujours quelque chose, performance mesurée
sur des panneaux non vus, avertissement quand le scan a servi à l'apprentissage.

**Why this priority**: honnêteté exigée par la constitution ; ne bloque pas l'usage.

**Independent Test**: ouvrir un scan d'un panneau vu à l'apprentissage et vérifier que
l'avertissement est visible sans action ; vérifier que les mises en garde sont accessibles en un
geste depuis n'importe quel écran.

**Acceptance Scenarios**:

1. **Given** un scan d'un panneau vu à l'apprentissage, **When** il est ouvert, **Then**
   l'avertissement est visible.
2. **Given** n'importe quel écran, **When** l'inspecteur cherche ce que valent les résultats,
   **Then** il trouve les mises en garde en un geste.

---

### Edge Cases

- Le scan est illisible ou tronqué : l'interface le dit à l'endroit où le scan devait
  apparaître, et propose de revenir à la liste.
- L'analyse échoue ou est interrompue : ce qui a déjà été analysé reste visible, l'erreur est
  dite, la reprise est possible.
- Le modèle de détection n'existe pas encore : l'interface le dit et indique comment le
  produire.
- L'inspecteur a demandé à son système de réduire les animations : les déplacements se font
  sans effet de mouvement, tout reste utilisable et aucune information n'est perdue.
- La fenêtre est petite ou très large : rien n'est coupé, la pièce garde la place principale.
- Rien n'est signalé au réglage choisi : la liste est vide et le dit.
- L'inspecteur utilise seulement le clavier : tout reste accessible, le repère de sélection est
  visible.

## Requirements *(mandatory)*

### Functional Requirements

**Fonctionnement**

- **FR-001**: Le site MUST fonctionner entièrement sur le poste de l'utilisateur : aucune image,
  aucun résultat ni aucune mesure d'usage ne quitte le poste, y compris pour les polices et les
  bibliothèques.
- **FR-002**: Le site MUST lister les scans disponibles sur le poste et permettre d'en ouvrir un.
- **FR-003**: Le site MUST afficher la pièce entière et permettre de zoomer et de se déplacer
  jusqu'au niveau de détail du scan.
- **FR-004**: Le site MUST lancer l'analyse d'un scan avec le détecteur existant et produire
  exactement les mêmes zones que la commande, pour les mêmes réglages.
- **FR-005**: Le site MUST conserver le résultat d'un scan analysé et le rouvrir sans nouveau
  calcul.
- **FR-006**: Le site MUST NOT modifier les scans ni écrire dans les données brutes.

**Continuité**

- **FR-007**: Entre le choix d'un scan et l'examen d'une zone, l'écran MUST NOT être vide, figé
  ou remplacé d'un bloc : chaque état se transforme visiblement dans le suivant.
- **FR-008**: Pendant l'analyse, la pièce MUST rester manipulable, et l'avancement MUST être
  montré sur la pièce elle-même, avec les réactions déjà trouvées.
- **FR-009**: Le passage des réactions aux zones, le déplacement vers une zone et le retour à la
  vue d'ensemble MUST être des transformations continues.
- **FR-010**: Les animations MUST porter une information (avancement, position, changement de
  réglage, hiérarchie) ; aucune n'est purement décorative, et aucune ne bloque une action.
- **FR-011**: Avec la préférence système de réduction des animations, le site MUST rester
  entièrement utilisable, sans effet de mouvement.

**Exploration**

- **FR-012**: Le site MUST afficher la liste des zones classées, et amener la vue sur une zone
  choisie ; la zone suivante et la précédente MUST être accessibles directement.
- **FR-013**: Le site MUST indiquer en permanence quelle partie de la pièce est à l'écran.
- **FR-014**: Le site MUST afficher pour une zone son rang, sa position, sa taille et son score,
  et permettre de masquer les marques.
- **FR-015**: Le site MUST permettre de régler la part de surface signalée et mettre à jour les
  zones et la liste pendant le réglage, sans relancer l'analyse.

**Honnêteté et identité**

- **FR-016**: Le site MUST rendre visibles les mises en garde du résumé de détection, et
  l'avertissement « panneau vu à l'apprentissage » sans action de l'utilisateur.
- **FR-017**: Le site MUST NOT distinguer de types de défauts ni présenter une zone comme un
  défaut certifié.
- **FR-018**: L'identité visuelle MUST être sobre et claire, avec une seule couleur d'accent ;
  cette couleur MUST être réservée à ce que le détecteur signale et à l'identité du site.
- **FR-019**: Tout MUST être utilisable au clavier, avec un repère de sélection visible, et les
  textes MUST rester lisibles (contraste suffisant) sur le fond clair.

### Key Entities

- **Scan** : une image de pièce disponible sur le poste ; analysé ou non.
- **Analyse** : le calcul de détection d'un scan, avec son avancement et ses réactions.
- **Réaction** : la réponse du détecteur à un endroit de la pièce.
- **Zone** : un groupe de réactions signalé, avec rang, position, taille, score.
- **Réglage** : la part de surface signalée.
- **Vue** : la partie de la pièce à l'écran et son niveau de zoom.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: La pièce est visible et manipulable moins de 2 secondes après le choix d'un scan.
- **SC-002**: Pendant toute une analyse, l'affichage ne reste jamais plus d'une seconde sans
  évolution visible de l'avancement, et la navigation reste fluide (sans saccade perceptible).
- **SC-003**: Aucun écran vide ni remplacement d'un bloc entre le choix d'un scan et l'examen
  d'une zone, vérifié par un parcours enregistré image par image.
- **SC-004**: Les zones affichées sont identiques à celles de la commande pour les mêmes
  réglages (100 % des zones, mêmes positions).
- **SC-005**: Le réglage de la part signalée met l'affichage à jour en moins d'un dixième de
  seconde, sans nouvelle analyse.
- **SC-006**: Rouvrir un scan déjà analysé affiche son résultat en moins de 3 secondes.
- **SC-007**: Aucune requête réseau ne sort du poste pendant un parcours complet.
- **SC-008**: Avec la réduction des animations activée, toutes les actions restent possibles et
  aucune information n'est perdue.
- **SC-009**: L'inspecteur atteint n'importe quelle zone des dix premières en un geste depuis la
  vue d'ensemble.

## Assumptions

- Un seul utilisateur, sur son poste ; pas de comptes, pas de partage, pas de déploiement
  distant.
- Le calcul se fait sur ce poste, avec le modèle final existant ; un scan demande environ une
  minute.
- Les scans proposés sont ceux déjà présents dans les données du projet ; l'ajout de scans
  venus d'ailleurs est hors périmètre de cette première version.
- L'interface est en français.
- La couleur d'accent et la pile technique sont à arrêter avec l'utilisateur avant le plan.
- L'annotation, la comparaison de scans, l'export de rapports et la distinction des types de
  défauts sont hors périmètre.
- Écran d'ordinateur ; l'usage sur téléphone n'est pas visé.
