# Feature Specification: Protocole d'évaluation de la détection de défauts

**Feature Branch**: `002-protocole-evaluation`

**Created**: 2026-12-20

**Status**: Draft

**Input**: User description: "Protocole d'évaluation indépendant de la méthode de détection : un détecteur fournit un score d'anomalie par tuile et déclare son découpage, sa méthode, ses paramètres, la version du code et sa graine. Le protocole vérifie, puis mesure en validation croisée par panneau entier la part des défauts de corrosion retrouvés pour un taux de fausses alarmes fixé, la courbe complète, les autres classes à part, le détail par lot et par panneau avec la variabilité. Tuiles non vérifiées comptées à part, tuiles hors pièce exclues, seuils lot par lot. Deux références sans apprentissage. Fichier de résultats et rapport lisible. Entraînement hors périmètre."

## User Scenarios & Testing *(mandatory)*

L'utilisateur est la personne qui mène les expériences de détection (« l'expérimentateur »).
Un « détecteur » est n'importe quelle méthode qui attribue à chaque tuile un score d'anomalie :
plus le score est haut, plus la tuile est suspecte.

### User Story 1 - Mesurer un détecteur de façon fiable (Priority: P1)

L'expérimentateur remet au protocole les scores d'un détecteur, accompagnés de sa déclaration
(découpage utilisé, méthode, paramètres, version du code, graine). Il obtient la mesure
principale : la part des défauts de corrosion retrouvés pour un taux de fausses alarmes fixé,
avec le détail par lot et par panneau, la moyenne et la variabilité entre lots, et pour chaque
chiffre le nombre de panneaux et de défauts sur lequel il repose.

**Why this priority**: sans mesure commune et honnête, deux méthodes ne peuvent pas être
comparées et aucune décision ne peut être prise. C'est aussi ce que la constitution exige de
tout résultat annoncé.

**Independent Test**: remettre des scores fabriqués dont le résultat est connu d'avance (un
détecteur parfait, un détecteur qui ne voit rien) et vérifier que le protocole rend exactement
les valeurs attendues.

**Acceptance Scenarios**:

1. **Given** des scores qui classent toutes les tuiles avec défaut au-dessus de toutes les
   tuiles saines, **When** le protocole est lancé, **Then** tous les défauts de corrosion sont
   retrouvés, à tous les taux de fausses alarmes, dans chaque lot.
2. **Given** des scores identiques pour toutes les tuiles, **When** le protocole est lancé,
   **Then** le résultat est celui d'un détecteur sans pouvoir de discrimination et le rapport
   le dit explicitement.
3. **Given** un défaut qui touche plusieurs tuiles dont une seule dépasse le seuil, **When** le
   protocole est lancé, **Then** ce défaut compte comme retrouvé, une seule fois.
4. **Given** une alarme sur une tuile non vérifiée, **When** le protocole est lancé, **Then**
   elle n'est comptée ni comme fausse alarme ni comme défaut retrouvé, mais dans un compteur à
   part.
5. **Given** des tuiles hors pièce avec des scores élevés, **When** le protocole est lancé,
   **Then** elles n'influencent aucun chiffre.
6. **Given** deux lots dont les scores ne sont pas à la même échelle, **When** le protocole est
   lancé, **Then** le seuil est déterminé séparément dans chaque lot et le résultat de chaque
   lot est inchangé si l'on multiplie tous ses scores par une constante positive.
7. **Given** un résultat produit, **When** l'expérimentateur le relit, **Then** chaque chiffre
   est accompagné du nombre de panneaux et de défauts concernés, et du découpage utilisé.

---

### User Story 2 - Refuser un résultat non fiable (Priority: P2)

Avant toute mesure, le protocole vérifie la déclaration et les scores. Si le découpage déclaré
n'est pas celui en vigueur, si des tuiles à évaluer n'ont pas de score, si des scores sont
invalides ou si la déclaration est incomplète, il refuse de produire un résultat et dit
précisément pourquoi.

**Why this priority**: un chiffre calculé sur un mauvais découpage ou sur une partie des tuiles
est pire que l'absence de chiffre, car il sera cité. Cette vérification rend la mesure de la
story 1 digne de confiance.

**Independent Test**: remettre tour à tour des scores avec un découpage périmé, une tuile
manquante, un score non numérique et une déclaration sans graine ; vérifier quatre refus
motivés et l'absence de fichier de résultats.

**Acceptance Scenarios**:

1. **Given** une déclaration citant un découpage qui n'est pas celui en vigueur, **When** le
   protocole est lancé, **Then** il refuse et nomme les deux découpages.
2. **Given** des scores où manque une tuile avec défaut ou une tuile saine, **When** le
   protocole est lancé, **Then** il refuse et indique combien de tuiles manquent et lesquelles
   (les premières).
3. **Given** un score absent, non numérique ou infini, **When** le protocole est lancé,
   **Then** il refuse et désigne la tuile.
4. **Given** une déclaration sans méthode, sans paramètres, sans version du code ou sans
   graine, **When** le protocole est lancé, **Then** il refuse et nomme le champ manquant.
5. **Given** des scores pour des tuiles inconnues ou en double, **When** le protocole est
   lancé, **Then** il refuse et le signale.
6. **Given** un refus, **When** l'expérimentateur regarde les sorties, **Then** aucun fichier de
   résultats ni rapport n'a été produit ou modifié.

---

### User Story 3 - Situer un résultat par rapport à des références (Priority: P3)

L'expérimentateur dispose de deux références qui ne demandent aucun apprentissage : des scores
tirés au hasard, et un score simple calculé directement sur les pixels de chaque tuile. Elles
passent par le même protocole que n'importe quel détecteur et donnent les deux repères entre
lesquels lire tout résultat futur.

**Why this priority**: la constitution impose de comparer toute méthode à une référence simple
mesurée sur le même découpage. Ces références donnent aussi le premier chiffre réel du projet.

**Independent Test**: produire les deux références sur les données actuelles, les évaluer, et
vérifier que la référence au hasard retrouve une part de défauts cohérente avec le hasard.

**Acceptance Scenarios**:

1. **Given** les tuiles du socle de données, **When** la référence au hasard est produite avec
   une graine donnée, **Then** les mêmes scores sont obtenus à chaque exécution.
2. **Given** la référence au hasard évaluée, **When** l'expérimentateur lit le résultat,
   **Then** la part de tuiles avec défaut dépassant le seuil est proche du taux de fausses
   alarmes fixé, à la variabilité d'échantillonnage près.
3. **Given** la référence sur les pixels, **When** elle est produite, **Then** elle n'utilise
   aucune annotation ni aucune information sur le statut des tuiles.
4. **Given** les deux références évaluées, **When** l'expérimentateur lit les rapports,
   **Then** ils ont exactement la même forme que celui de n'importe quel détecteur.

---

### User Story 4 - Lire la courbe complète et les autres classes (Priority: P4)

L'expérimentateur obtient, en plus de la mesure principale, la courbe complète des défauts
retrouvés en fonction du taux de fausses alarmes, une mesure de séparation globale entre
tuiles avec défaut et tuiles saines, et les mêmes mesures pour les classes autres que la
corrosion, présentées à part.

**Why this priority**: utile pour comprendre un détecteur et choisir un point de
fonctionnement, mais la décision se prend sur la mesure principale.

**Independent Test**: sur des scores fabriqués, vérifier que la courbe est croissante, passe
par les points attendus, et que les autres classes sont rapportées séparément de la corrosion.

**Acceptance Scenarios**:

1. **Given** des scores évalués, **When** la courbe est produite, **Then** la part de défauts
   retrouvés ne diminue jamais quand le taux de fausses alarmes augmente.
2. **Given** des défauts de plusieurs classes, **When** le résultat est produit, **Then** la
   corrosion et chaque autre classe ont leurs propres chiffres, jamais additionnés.
3. **Given** une classe présente sur un seul panneau ou par moins de cinq défauts, **When** le
   résultat est produit, **Then** son chiffre est donné avec la mention que l'effectif est trop
   faible pour conclure.

---

### Edge Cases

- Un lot ne contient aucun défaut de corrosion : il est exclu de la moyenne de la mesure
  principale et signalé ; ses fausses alarmes restent rapportées.
- Un lot ne contient aucune tuile saine : son seuil ne peut pas être déterminé ; le lot est
  signalé comme non évaluable plutôt qu'évalué avec un seuil d'un autre lot.
- Un lot contient si peu de tuiles saines que le taux de fausses alarmes demandé correspond à
  moins d'une tuile : le taux réellement atteint est rapporté à côté du taux demandé.
- Plusieurs tuiles ont exactement le même score que le seuil : elles ne sont pas en alarme
  (il faut dépasser le seuil), et le taux réellement atteint est rapporté.
- Un défaut n'est touché que par des tuiles hors pièce ou sans score : il est compté comme non
  évaluable et signalé, pas comme manqué.
- Un même défaut physique est annoté sur deux acquisitions du même panneau : il compte une fois
  par acquisition ; le rapport rappelle que les défauts sont comptés par acquisition.
- Les scores couvrent aussi des tuiles non vérifiées ou hors pièce : acceptés ; seules les
  tuiles avec défaut et saines sont obligatoires.
- Un résultat existe déjà pour la même méthode et le même découpage : il n'est pas écrasé en
  silence.

## Requirements *(mandatory)*

### Functional Requirements

**Entrées et vérifications**

- **FR-001**: Le protocole MUST accepter les scores de tout détecteur sous une forme unique :
  un score numérique par tuile, plus haut signifiant plus suspect.
- **FR-002**: Le protocole MUST exiger une déclaration contenant le découpage utilisé, le nom
  de la méthode, ses paramètres, la version du code et la graine aléatoire.
- **FR-003**: Le protocole MUST refuser toute évaluation dont le découpage déclaré n'est pas le
  découpage en vigueur.
- **FR-004**: Le protocole MUST refuser toute évaluation où une tuile avec défaut ou une tuile
  saine n'a pas de score valide, où une tuile est inconnue ou en double.
- **FR-005**: Un refus MUST être motivé précisément et MUST NOT produire ni modifier de
  résultat.

**Mesures**

- **FR-006**: Un défaut MUST être compté comme retrouvé si au moins une des tuiles qui le
  touchent a un score qui dépasse le seuil ; il compte une seule fois.
- **FR-007**: Le taux de fausses alarmes MUST être la part des tuiles saines dont le score
  dépasse le seuil. Les tuiles non vérifiées et hors pièce MUST NOT entrer dans ce taux.
- **FR-008**: Le seuil MUST être déterminé séparément pour chaque lot, à partir des seules
  tuiles saines de ce lot, pour atteindre le taux de fausses alarmes fixé.
- **FR-009**: La mesure principale MUST être la part des défauts de corrosion (`corrosion` et
  `pit_corrosion` réunis) retrouvés à des taux de fausses alarmes fixés, par défaut 1 % et 5 %.
- **FR-010**: Le protocole MUST rapporter la mesure principale par lot et par panneau, sa
  moyenne et son écart entre lots, et le total tous lots confondus.
- **FR-011**: Chaque chiffre MUST être accompagné du nombre de panneaux, de défauts et de
  tuiles saines sur lequel il repose, et du taux de fausses alarmes réellement atteint.
- **FR-012**: Les alarmes sur tuiles non vérifiées MUST être comptées à part, par lot.
- **FR-013**: Le protocole MUST produire la courbe complète des défauts retrouvés en fonction
  du taux de fausses alarmes, par lot, et une mesure de séparation globale entre tuiles avec
  défaut et tuiles saines.
- **FR-014**: Les classes autres que la corrosion MUST être mesurées de la même façon et
  rapportées séparément, avec une mention explicite quand l'effectif est trop faible.
- **FR-015**: Le résultat MUST être invariant, lot par lot, à toute transformation croissante
  des scores de ce lot.

**Références**

- **FR-016**: Le protocole MUST fournir une référence au hasard, reproductible à partir d'une
  graine.
- **FR-017**: Le protocole MUST fournir une référence calculée sur les seuls pixels de chaque
  tuile, sans apprentissage, sans annotation et sans connaissance du statut des tuiles.
- **FR-018**: Les références MUST passer par les mêmes vérifications et les mêmes mesures que
  tout détecteur.

**Sorties**

- **FR-019**: Le protocole MUST produire un fichier de résultats exploitable par un programme
  et un rapport lisible, contenant la déclaration du détecteur, le découpage, les paramètres du
  protocole et toutes les mesures.
- **FR-020**: Deux évaluations des mêmes scores MUST produire des résultats identiques.
- **FR-021**: Le protocole MUST NOT écraser en silence un résultat existant pour la même
  méthode et le même découpage.
- **FR-022**: Le protocole MUST NOT écrire dans les données brutes ni modifier les produits du
  socle de données.

### Key Entities *(include if feature involves data)*

- **Scores** : pour un détecteur, un score d'anomalie par tuile.
- **Déclaration** : ce qui accompagne des scores : découpage, méthode, paramètres, version du
  code, graine.
- **Point de fonctionnement** : un taux de fausses alarmes fixé et, pour chaque lot, le seuil
  qui y correspond et le taux réellement atteint.
- **Mesure** : part de défauts retrouvés d'une classe, à un point de fonctionnement, pour un
  lot ou un panneau, avec ses effectifs.
- **Résultat d'évaluation** : l'ensemble des mesures d'un détecteur sur un découpage, avec sa
  déclaration et les paramètres du protocole.
- **Référence** : un détecteur sans apprentissage (au hasard, ou sur les pixels) servant de
  repère.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sur des scores fabriqués au résultat connu (détecteur parfait, détecteur
  inversé, scores constants), le protocole rend exactement les valeurs attendues.
- **SC-002**: 100 % des entrées invalides prévues (découpage périmé, tuile manquante, tuile
  inconnue ou en double, score invalide, déclaration incomplète) sont refusées avec un motif
  qui désigne le problème, et sans aucun fichier produit.
- **SC-003**: Deux évaluations des mêmes scores produisent des fichiers de résultats
  identiques.
- **SC-004**: Dans le rapport, 100 % des chiffres de performance sont accompagnés de leurs
  effectifs (panneaux, défauts, tuiles saines) et du découpage.
- **SC-005**: Les deux références sont produites et évaluées sur les données actuelles en
  moins de 10 minutes sur le poste de travail de référence.
- **SC-006**: Pour la référence au hasard, la part de tuiles avec défaut dépassant le seuil
  s'écarte du taux de fausses alarmes fixé de moins de trois écarts-types d'échantillonnage.
- **SC-007**: L'expérimentateur peut dire en moins de 2 minutes, à partir du seul rapport,
  quelle part des défauts de corrosion un détecteur retrouve à 1 % et à 5 % de fausses alarmes,
  et sur combien de défauts ce chiffre repose.
- **SC-008**: Après une évaluation, les données brutes et les produits du socle de données
  sont strictement inchangés.

## Assumptions

- Le socle de données (fonctionnalité 001) a été produit : tuiles avec statut, liens entre
  tuiles et défauts, découpage en vigueur.
- Le protocole juge des scores par tuile. Les mesures au pixel (qualité des contours) sont hors
  périmètre ; elles ne s'appliqueraient de toute façon qu'aux défauts annotés par polygone.
- « Touche » a le sens du socle de données : la boîte englobante du défaut recouvre la tuile.
- Les défauts sont comptés par acquisition : un même défaut physique annoté sur deux scans du
  même panneau compte deux fois.
- En validation croisée, c'est le détecteur qui garantit que chaque tuile a été notée par un
  modèle n'ayant vu aucune tuile du même panneau. Le protocole ne peut pas le vérifier ; il
  l'exige dans la déclaration et le rappelle dans le rapport.
- Le taux de fausses alarmes est lu sur les tuiles saines du lot évalué : c'est un point de la
  courbe, pas un seuil choisi à l'avance. Le rapport le dit.
- Taux de fausses alarmes par défaut : 1 % et 5 %, paramétrables.
- Les tuiles se recouvrent ; les fausses alarmes sont comptées en tuiles et non en zones.
- Avec un seul panneau dans quatre lots sur cinq, « par lot » et « par panneau » coïncident
  presque ; le détail par panneau sert surtout au lot qui en contient plusieurs.
- Les résultats sont écrits avec les autres produits dérivés, hors gestion de versions ; seuls
  le code, le découpage et les spécifications sont versionnés.
- L'entraînement de modèles, le choix d'une méthode et le suivi d'expériences sont hors
  périmètre.
