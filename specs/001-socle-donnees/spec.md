# Feature Specification: Socle de données pour la détection de défauts

**Feature Branch**: `001-socle-donnees`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Socle de données pour la détection de défauts sur scans de carlingues d'hélicoptère : catalogue des panneaux, annotations normalisées, découpage en tuiles, découpage entraînement / test par panneau entier, rapport de synthèse. Le tout régénérable depuis data/raw, sans jamais y écrire. L'entraînement et le choix des modèles sont hors périmètre."

## User Scenarios & Testing *(mandatory)*

L'utilisateur est la personne qui mène les expériences de détection de défauts (ci-après
« l'expérimentateur »).

### User Story 1 - Savoir exactement quelles données existent (Priority: P1)

L'expérimentateur lance la préparation des données et obtient un catalogue : la liste des
panneaux physiques, les acquisitions (scans distincts) de chacun, toutes les images qui
représentent chaque acquisition (formats, variantes gamma, copies tournées ou ré-annotées),
l'image retenue comme référence pour chaque acquisition, et un jeu unique d'annotations par
acquisition, ramené au repère de cette image de référence.

**Why this priority**: sans ce regroupement, un même panneau compte plusieurs fois, les
annotations de variantes différentes ne se superposent pas, et tout ce qui suit (tuiles,
découpage, métriques) est faux. C'est aussi la seule étape qui apporte de la valeur seule :
elle dit combien de panneaux et de défauts sont réellement disponibles.

**Independent Test**: lancer la préparation sur les données brutes actuelles, puis vérifier à
la main sur trois panneaux que les images regroupées montrent bien la même pièce et que les
défauts annotés retombent au bon endroit sur l'image de référence.

**Acceptance Scenarios**:

1. **Given** une acquisition présente en cinq formats et une variante gamma, **When** le
   catalogue est produit, **Then** elle apparaît une seule fois, avec ses six images rattachées
   et une image de référence sans perte.
1b. **Given** deux fichiers de même nom mais issus de deux scans différents de la même pièce,
   **When** le catalogue est produit, **Then** ils forment deux acquisitions distinctes du même
   panneau, et les annotations de l'une ne sont jamais reportées sur l'autre.
2. **Given** une acquisition annotée sur une variante tournée ou retournée par rapport à
   l'image de référence, **When** les annotations sont normalisées, **Then** chaque défaut est
   exprimé dans le repère de l'image de référence et recouvre la même zone de la pièce.
3. **Given** une acquisition annotée dans deux fichiers de richesse différente, **When** les
   annotations sont normalisées, **Then** un seul jeu est retenu pour cette acquisition, l'autre
   est conservé comme source secondaire, et l'acquisition est signalée « annotation incomplète
   possible ».
4. **Given** une acquisition dont seule une image avec perte existe, **When** le catalogue est
   produit, **Then** cette image est retenue comme référence et l'acquisition est marquée
   « référence avec perte ».
5. **Given** un fichier image illisible ou tronqué, **When** le catalogue est produit,
   **Then** le fichier est listé comme écarté avec la raison, et la préparation continue.

---

### User Story 2 - Disposer de tuiles exploitables (Priority: P2)

L'expérimentateur obtient, pour chaque panneau, un ensemble de tuiles de taille fixe couvrant
toute la surface, chacune accompagnée de son panneau d'origine, de sa position et de la liste
des défauts qu'elle contient. Il peut ainsi séparer les tuiles saines, les tuiles défectueuses
et les tuiles au statut incertain.

**Why this priority**: les scans sont trop grands pour être traités d'un bloc ; les tuiles
sont l'unité de travail de toutes les expériences. Elles dépendent du catalogue.

**Independent Test**: produire les tuiles d'un seul panneau annoté, puis vérifier que la
réunion des tuiles recouvre tout le panneau et que chaque défaut annoté se retrouve dans au
moins une tuile, au bon endroit.

**Acceptance Scenarios**:

1. **Given** un panneau du catalogue, **When** les tuiles sont produites, **Then** toute la
   surface du panneau est couverte et chaque tuile porte son panneau et sa position.
2. **Given** un défaut à cheval sur plusieurs tuiles, **When** les tuiles sont produites,
   **Then** le défaut est rattaché à chacune des tuiles qu'il touche, avec sa partie visible.
3. **Given** un panneau signalé « annotation incomplète possible », **When** les tuiles sont
   produites, **Then** ses tuiles sans défaut annoté sont marquées « non vérifiées » et non
   « saines ».
4. **Given** une zone de l'image hors de la pièce (fond, bord de scan), **When** les tuiles
   sont produites, **Then** les tuiles correspondantes sont marquées « hors pièce » et
   exclues des tuiles saines.
5. **Given** le poste de travail de référence, **When** les tuiles du plus grand scan sont
   produites, **Then** l'opération se termine sans saturer la mémoire.

---

### User Story 3 - Disposer d'un découpage fiable pour évaluer (Priority: P3)

L'expérimentateur obtient un découpage figé des panneaux en lots, utilisable en validation
croisée, où un panneau entier appartient à un seul lot. Ce découpage est enregistré, daté et
identifié, pour que chaque résultat futur puisse citer le découpage sur lequel il a été mesuré.

**Why this priority**: c'est la garantie que les scores futurs ne sont pas gonflés par des
tuiles quasi identiques réparties entre entraînement et test. Il dépend du catalogue et des
tuiles.

**Independent Test**: produire le découpage, puis vérifier qu'aucun panneau n'apparaît dans
deux lots et que relancer la production redonne exactement le même découpage.

**Acceptance Scenarios**:

1. **Given** le catalogue et les tuiles, **When** le découpage est produit, **Then** chaque
   panneau appartient à exactement un lot, avec toutes ses tuiles.
2. **Given** un découpage déjà produit, **When** il est produit à nouveau sur les mêmes
   données, **Then** le résultat est identique.
3. **Given** des défauts de corrosion présents sur peu de panneaux, **When** le découpage est
   produit, **Then** chaque lot contient au moins un panneau avec de la corrosion, ou bien
   l'impossibilité est signalée explicitement.
4. **Given** un nouveau panneau ajouté aux données brutes, **When** le découpage est produit,
   **Then** un nouveau découpage, avec un nouvel identifiant, est créé et l'ancien reste
   consultable.

---

### User Story 4 - Lire un état des lieux chiffré (Priority: P4)

L'expérimentateur consulte un rapport de synthèse : nombre de panneaux, de tuiles saines,
défectueuses, non vérifiées et hors pièce, nombre de défauts par classe, par panneau et par
lot, liste des fichiers écartés et des panneaux signalés.

**Why this priority**: il rend visibles les limites des données (classes rares, panneaux mal
annotés) avant toute expérience, mais il ne bloque pas les autres étapes.

**Independent Test**: comparer les totaux du rapport à un comptage manuel des annotations
sources sur deux panneaux.

**Acceptance Scenarios**:

1. **Given** une préparation terminée, **When** le rapport est consulté, **Then** il donne
   les comptes par classe, par panneau et par lot, et ces comptes sont cohérents entre eux.
2. **Given** des fichiers écartés ou des panneaux signalés, **When** le rapport est consulté,
   **Then** ils y figurent avec la raison.

---

### Edge Cases

- Une image de référence et sa variante annotée n'ont pas les mêmes dimensions, même après
  rotation : le panneau est signalé « repère à vérifier » et ses annotations ne sont pas
  utilisées tant que la correspondance n'est pas établie.
- Un fichier d'annotation désigne une image absente : il est écarté avec la raison.
- Une annotation porte une classe inconnue de la liste attendue : elle est conservée sous sa
  classe d'origine et signalée dans le rapport.
- Une annotation est une ligne brisée (ni rectangle ni polygone) : elle est conservée avec sa
  nature propre et ne compte pas comme un masque précis.
- Un défaut annoté dépasse les limites de l'image : il est rogné aux limites et signalé.
- Deux images du même panneau se ressemblent sans qu'on puisse établir qu'elles viennent du
  même scan : elles sont traitées comme deux acquisitions distinctes (aucun report
  d'annotation), mais restent dans le même panneau et donc dans le même lot.
- Une image de calibration (règle graduée posée sur la pièce) est cataloguée comme telle et
  exclue des tuiles.
- Un même nom de panneau apparaît dans deux sessions d'acquisition : voir les hypothèses.
- Les données brutes sont incomplètes (panneau présent dans un seul format, session tronquée) :
  la préparation aboutit avec ce qui existe et le signale.
- Trop peu de panneaux pour le nombre de lots demandé : le découpage est refusé avec un
  message explicite plutôt que produit de façon dégradée.

## Requirements *(mandatory)*

### Functional Requirements

**Catalogue**

- **FR-001**: Le système MUST recenser tous les fichiers des données brutes et rattacher
  chaque image à un panneau physique unique et, au sein de ce panneau, à une acquisition,
  quels que soient son format, sa variante gamma, son orientation ou son dossier d'origine.
- **FR-001b**: Deux images ne MUST être rattachées à la même acquisition que si leur contenu
  le prouve ; le nom de fichier seul ne suffit pas. Dans le doute, elles sont séparées.
- **FR-002**: Le système MUST désigner pour chaque acquisition une image de référence, en
  préférant une image sans perte et sans correction gamma ; à défaut, il MUST retenir la
  meilleure image disponible et marquer l'acquisition en conséquence.
- **FR-003**: Le système MUST enregistrer pour chaque image ses dimensions, sa nature (avec ou
  sans perte, variante gamma ou non) et son lien géométrique avec l'image de référence.
- **FR-004**: Le système MUST écarter, en le consignant avec la raison, tout fichier illisible,
  tronqué ou non rattachable, sans interrompre la préparation.

**Annotations**

- **FR-005**: Le système MUST produire pour chaque acquisition annotée un jeu unique
  d'annotations, exprimé dans le repère de son image de référence. Une annotation MUST NOT
  être reportée d'une acquisition à une autre.
- **FR-006**: Le système MUST conserver pour chaque défaut sa classe d'origine, sa nature
  (rectangle, polygone, ligne brisée) et le fichier source dont il provient.
- **FR-007**: Quand plusieurs fichiers annotent la même acquisition, le système MUST en retenir
  un seul comme jeu principal selon une règle explicite et documentée, conserver les autres
  comme sources secondaires, et signaler l'acquisition « annotation incomplète possible » si
  les jeux diffèrent.
- **FR-008**: Le système MUST refuser d'utiliser les annotations d'une image dont le lien
  géométrique avec l'image de référence ne peut pas être établi avec certitude, et le signaler.

**Tuiles**

- **FR-009**: Le système MUST découper chaque image de référence en tuiles de taille fixe,
  paramétrable, couvrant toute la surface, avec un recouvrement paramétrable.
- **FR-010**: Chaque tuile MUST porter son panneau d'origine, sa position dans l'image de
  référence et la liste des défauts qu'elle touche, avec leur partie visible dans la tuile.
- **FR-011**: Chaque tuile MUST recevoir un statut parmi : défectueuse, saine, non vérifiée
  (panneau à l'annotation incomplète ou non annoté), hors pièce.
- **FR-012**: Le découpage MUST pouvoir traiter le plus grand scan sans charger l'image entière
  en mémoire.

**Découpage en lots**

- **FR-013**: Le système MUST répartir les panneaux en lots de validation croisée, un panneau
  entier et toutes ses représentations appartenant à un seul lot.
- **FR-014**: Le découpage MUST être déterministe, enregistré dans un fichier lisible, et
  porter un identifiant qui change dès que son contenu change.
- **FR-015**: Le système MUST équilibrer au mieux la présence de corrosion entre les lots et
  signaler tout lot qui n'en contient pas.
- **FR-016**: Le système MUST conserver les découpages antérieurs quand un nouveau est produit.

**Transversal**

- **FR-017**: Le système MUST NOT créer, modifier ni supprimer quoi que ce soit dans les
  données brutes.
- **FR-018**: Tous les produits MUST être régénérables à l'identique à partir des données
  brutes et des mêmes paramètres.
- **FR-019**: Le système MUST produire un rapport de synthèse lisible : panneaux, tuiles par
  statut, défauts par classe, par panneau et par lot, fichiers écartés, panneaux signalés,
  paramètres utilisés.
- **FR-020**: Chaque étape (catalogue, annotations, tuiles, découpage, rapport) MUST pouvoir
  être lancée seule, à condition que les étapes dont elle dépend aient été produites.

### Key Entities *(include if feature involves data)*

- **Panneau** : une pièce physique scannée. Identifié de façon unique ; possède une ou
  plusieurs acquisitions. C'est l'unité du découpage en lots.
- **Acquisition** : un scan distinct d'un panneau. Possède une ou plusieurs images de même
  contenu, une image de référence, au plus un jeu principal d'annotations, des signalements.
- **Image** : un fichier représentant une acquisition. Caractérisée par
  son format, ses dimensions, sa nature (perte, gamma) et son lien géométrique avec l'image
  de référence.
- **Défaut** : une zone annotée sur un panneau. Caractérisé par sa classe, sa nature
  (rectangle, polygone, ligne brisée), sa géométrie dans le repère de référence et sa source.
- **Tuile** : une fenêtre de taille fixe dans une image de référence. Caractérisée par son
  panneau, son acquisition, sa position, son statut et les défauts qu'elle touche.
- **Découpage** : une répartition identifiée et datée des panneaux en lots.
- **Signalement** : une réserve attachée à un panneau ou à un fichier (annotation incomplète
  possible, référence avec perte, repère à vérifier, fichier écarté).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100 % des fichiers des données brutes sont soit rattachés à un panneau, soit
  listés comme écartés avec une raison ; aucun n'est ignoré en silence.
- **SC-002**: Sur un contrôle visuel de trois panneaux, dont un annoté sur une variante
  tournée, 100 % des défauts normalisés recouvrent la bonne zone de la pièce.
- **SC-003**: Le nombre total de défauts par classe dans le rapport est égal au comptage des
  annotations sources retenues, à l'unité près.
- **SC-004**: Aucun panneau n'apparaît dans plus d'un lot (0 fuite), vérifié automatiquement à
  chaque production du découpage.
- **SC-005**: Deux préparations successives sur les mêmes données et paramètres produisent des
  résultats identiques.
- **SC-006**: La préparation complète des données actuelles s'achève sur le poste de travail de
  référence en moins de 30 minutes, sans saturer la mémoire.
- **SC-007**: Après la préparation, les données brutes sont strictement inchangées (mêmes
  fichiers, mêmes contenus).
- **SC-008**: L'expérimentateur peut dire en moins de 5 minutes, à partir du seul rapport,
  combien de panneaux, de tuiles saines et de défauts de corrosion sont disponibles par lot.

## Assumptions

- Les données brutes sont celles actuellement présentes : deux sessions d'acquisition et un
  dossier de scans ré-annotés. La seconde session est incomplète et on fait avec.
- Un même nom de panneau dans deux sessions d'acquisition désigne la même pièce physique : les
  deux acquisitions sont donc placées dans le même lot. C'est le choix le plus prudent contre
  les fuites ; il sera révisé si l'on apprend que ce sont des pièces différentes.
- Constat sur les données actuelles : les suffixes `A` et `B`, et parfois deux formats d'un
  même nom, désignent des scans différents de la même pièce (décalés ou retournés), pas des
  copies. Un nom de fichier identifie donc le panneau, jamais l'acquisition.
- Les fichiers du dossier de ré-annotation sont des copies tournées d'images des sessions ;
  quand deux fichiers annotent la même acquisition, le plus riche est le jeu principal.
- Un panneau sans fichier d'annotation n'est pas « sain » : ses tuiles sont « non vérifiées ».
- La taille des tuiles et leur recouvrement sont des paramètres ; leurs valeurs par défaut
  seront fixées au moment du plan, en fonction de la taille des défauts observés.
- Les classes sont conservées telles qu'annotées ; aucun regroupement (par exemple `corrosion`
  et `pit_corrosion`) n'est fait à cette étape.
- La distinction entre pièce et fond repose sur un critère simple d'intensité ; un détourage
  précis de la pièce est hors périmètre.
- L'entraînement, le choix des modèles, l'évaluation des performances et toute interface
  d'annotation sont hors périmètre.
- Un seul utilisateur lance la préparation, en local, sur le poste de travail de référence.
