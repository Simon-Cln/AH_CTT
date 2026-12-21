# Feature Specification: Mesure localisée des défauts retrouvés

**Feature Branch**: `004-mesure-localisee`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Aujourd'hui un défaut compte comme retrouvé si la tuile qui le contient est suspecte, même si le détecteur réagit ailleurs dans la tuile. Vérifier qu'il réagit au bon endroit."

## Contexte

Le protocole (002, corrigé par 003) juge un score par tuile. Une tuile de 1 024 px peut contenir
un petit défaut annoté et, ailleurs, une zone qui fait réagir le détecteur : le défaut est alors
compté comme retrouvé à tort. Le contrôle visuel du classifieur supervisé a montré ce cas : il
réagit sur de larges zones de surface dégradée, pas précisément sur les défauts annotés.

Cette fonctionnalité ajoute une seconde mesure, plus stricte, sans retirer la première.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Savoir si le détecteur réagit au bon endroit (Priority: P1)

L'expérimentateur remet, en plus des scores par tuile, la liste des endroits où son détecteur
réagit, chacun avec un score. Il obtient une mesure localisée : un défaut n'est retrouvé que si
une réaction suffisamment forte tombe sur lui, à une tolérance près.

**Why this priority**: c'est ce qui distingue un détecteur de défauts d'un détecteur de zones.
Sans cette mesure, un modèle qui s'allume partout sur les surfaces abîmées paraît excellent.

**Independent Test**: fabriquer une tuile avec un défaut dans un coin et une réaction forte dans
le coin opposé ; la mesure par tuile compte le défaut, la mesure localisée ne le compte pas.

**Acceptance Scenarios**:

1. **Given** une réaction forte située sur un défaut, **When** le protocole est lancé, **Then**
   le défaut est retrouvé par la mesure localisée.
2. **Given** une réaction forte dans la même tuile mais hors du défaut et de sa tolérance,
   **When** le protocole est lancé, **Then** le défaut est retrouvé par la mesure par tuile et
   manqué par la mesure localisée.
3. **Given** une réaction située juste à côté d'un défaut, à moins de la tolérance, **When** le
   protocole est lancé, **Then** le défaut est retrouvé.
4. **Given** un défaut à cheval sur deux tuiles et une réaction placée dans la tuile voisine,
   sur le défaut, **When** le protocole est lancé, **Then** le défaut est retrouvé.
5. **Given** les mêmes entrées, **When** l'expérimentateur lit le rapport, **Then** les deux
   mesures sont présentées côte à côte, avec les mêmes taux de fausses alarmes et les mêmes
   effectifs.

---

### User Story 2 - Garder des fausses alarmes comparables (Priority: P2)

La mesure localisée fixe son seuil de la même façon que la mesure par tuile : scan par scan,
sur les tuiles saines, où une tuile est en alarme dès qu'une de ses réactions dépasse le seuil.
Les deux mesures se lisent ainsi au même taux de fausses alarmes.

**Why this priority**: une mesure plus stricte sur les défauts n'a de sens que si le prix en
fausses alarmes est le même.

**Independent Test**: vérifier que le taux de fausses alarmes atteint par la mesure localisée
ne dépasse jamais le taux demandé, scan par scan.

**Acceptance Scenarios**:

1. **Given** des réactions sur des tuiles saines, **When** le protocole est lancé, **Then** le
   nombre de tuiles saines en alarme ne dépasse pas le nombre autorisé par le taux demandé,
   dans chaque scan.
2. **Given** une tuile saine sans aucune réaction, **When** le protocole est lancé, **Then**
   elle n'est jamais en alarme.
3. **Given** un scan non mesurable au sens de 003, **When** le protocole est lancé, **Then**
   ses défauts sont écartés de la mesure localisée comme de la mesure par tuile.

---

### User Story 3 - Refuser des réactions invalides (Priority: P3)

Le protocole vérifie la liste des réactions comme il vérifie les scores : tuile connue, position
dans la tuile, score valide. Sinon il refuse, sans rien produire.

**Why this priority**: mêmes garanties que le reste du protocole.

**Independent Test**: remettre une réaction sur une tuile inconnue, hors de la tuile, ou au
score invalide ; trois refus motivés.

**Acceptance Scenarios**:

1. **Given** une réaction rattachée à une tuile inconnue, **When** le protocole est lancé,
   **Then** il refuse et nomme la tuile.
2. **Given** une réaction placée hors de sa tuile, **When** le protocole est lancé, **Then** il
   refuse et nomme la tuile.
3. **Given** une réaction au score absent, non numérique ou infini, **When** le protocole est
   lancé, **Then** il refuse.
4. **Given** aucune liste de réactions, **When** le protocole est lancé, **Then** seule la
   mesure par tuile est produite, comme avant, et le rapport dit que la mesure localisée n'a
   pas été demandée.

---

### Edge Cases

- Un détecteur ne fournit aucune réaction pour certaines tuiles : elles ne sont jamais en
  alarme ; ce n'est pas une erreur.
- Plusieurs réactions tombent sur le même défaut : il compte une fois.
- Une réaction tombe sur deux défauts qui se chevauchent : les deux sont retrouvés.
- Une réaction est fournie sur une tuile non vérifiée ou hors pièce : elle est ignorée.
- Des tuiles se chevauchent : une même zone peut porter des réactions venues de deux tuiles ;
  chacune compte pour sa tuile côté fausses alarmes, et toutes comptent côté défauts.
- Un défaut annoté par un rectangle large : toute réaction dans le rectangle le retrouve ; le
  rapport rappelle que les rectangles sont des annotations grossières.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Le protocole MUST accepter, en option, une liste de réactions : pour une tuile,
  une position dans la tuile et un score, plus haut signifiant plus suspect.
- **FR-002**: Sans cette liste, le protocole MUST se comporter exactement comme avant.
- **FR-003**: Le protocole MUST refuser une liste contenant une tuile inconnue, une position
  hors de la tuile ou un score invalide, sans rien produire.
- **FR-004**: Pour la mesure localisée, le score d'une tuile MUST être le plus haut score de
  ses réactions ; une tuile sans réaction n'est jamais en alarme.
- **FR-005**: Le seuil de la mesure localisée MUST être déterminé scan par scan sur les tuiles
  saines, avec la même règle et les mêmes taux que la mesure par tuile.
- **FR-006**: Un défaut MUST être retrouvé par la mesure localisée si au moins une réaction de
  son scan, de score supérieur au seuil, tombe dans sa boîte englobante élargie d'une
  tolérance paramétrable.
- **FR-007**: La mesure localisée MUST porter sur les mêmes défauts, les mêmes scans mesurables
  et les mêmes groupes de classes que la mesure par tuile.
- **FR-008**: Le résultat MUST donner la mesure localisée par scan, par panneau, par lot et au
  total, avec moyenne et écart entre lots, effectifs et taux de fausses alarmes atteint.
- **FR-009**: Le rapport MUST présenter les deux mesures côte à côte pour la corrosion, et
  indiquer la tolérance utilisée.
- **FR-010**: La liste de réactions MUST être consignée dans la déclaration du détecteur par la
  manière dont elle est produite (paramètres), comme le reste.
- **FR-011**: Toutes les garanties existantes (reproductibilité, refus sans écriture, absence
  d'écriture dans les données) MUST rester satisfaites.

### Key Entities

- **Réaction** : un endroit d'une tuile où le détecteur signale quelque chose, avec un score.
- **Tolérance** : distance, en pixels du scan, dont on élargit la boîte d'un défaut pour
  accepter une réaction voisine.
- **Mesure localisée** : part des défauts sur lesquels tombe une réaction au-dessus du seuil.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sur un cas fabriqué où la réaction est dans la bonne tuile mais au mauvais
  endroit, la mesure par tuile retrouve le défaut et la mesure localisée ne le retrouve pas.
- **SC-002**: Avec une tolérance nulle, la mesure localisée n'est jamais supérieure à ce qu'on
  obtiendrait en comptant par tuile avec les mêmes scores (le plus haut score des réactions de
  chaque tuile).
- **SC-003**: Sans liste de réactions, les résultats sont identiques à ceux d'avant.
- **SC-004**: 100 % des listes invalides prévues sont refusées avec un motif, sans fichier
  produit.
- **SC-005**: Le classifieur supervisé est mesuré des deux façons et le journal donne les deux
  chiffres.
- **SC-006**: Une évaluation complète reste sous 30 secondes.

## Assumptions

- La tolérance par défaut est de 32 px, soit environ la taille d'une case de description à la
  résolution de base ; elle est paramétrable et consignée dans le résultat.
- La position d'une réaction est donnée dans le repère de sa tuile ; le protocole la ramène au
  repère du scan grâce à la position de la tuile.
- Un défaut est représenté par sa boîte englobante, comme dans le reste du protocole ; les
  contours précis des polygones ne sont pas exploités.
- L'annotation ne couvrant que les plus gros défauts, une réaction hors de tout défaut annoté
  n'est pas forcément une erreur ; la mesure localisée ne juge que les défauts annotés.
- Le nombre de réactions par tuile est libre ; c'est au détecteur de choisir ce qu'il signale.
