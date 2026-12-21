# Feature Specification: Mesurer la détection de tous les défauts, sans distinction de type

**Feature Branch**: `005-tous-defauts`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Les zones annotées sont des défauts. On n'a pas accès à un expert et on ne peut pas certifier d'autres défauts : faire avec ce qu'on a. Aujourd'hui on ne cherche pas à différencier les types de défauts, on cherche juste à les trouver."

## Contexte

Le protocole mesure aujourd'hui la corrosion comme mesure principale et les autres types à part.
Il parle de « fausses alarmes » pour les alertes sur les tuiles sans défaut annoté. Deux
décisions de l'utilisateur rendent ces choix inadaptés :

- on cherche à trouver les défauts, quel que soit leur type ;
- l'annotation ne couvre que les plus gros défauts, et personne ne peut certifier le reste : une
  alerte hors annotation n'est ni une erreur avérée ni un défaut avéré.

Cette fonctionnalité modifie FR-009 et FR-014 de 002 et le vocabulaire des rapports.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mesurer la détection des défauts, tous types confondus (Priority: P1)

L'expérimentateur obtient comme mesure principale la part de tous les défauts annotés
retrouvés, par tuile et au bon endroit, pour une part donnée de tuiles sans annotation
signalées. Le détail par type reste disponible, au second plan.

**Why this priority**: c'est l'objectif fixé ; une mesure centrée sur un seul type ne dit pas si
l'on trouve les défauts.

**Independent Test**: sur un cas fabriqué mêlant plusieurs types, la mesure principale compte
tous les défauts, et la somme des détails par type lui est égale.

**Acceptance Scenarios**:

1. **Given** des défauts de plusieurs types, **When** le protocole est lancé, **Then** la mesure
   principale porte sur l'ensemble des défauts mesurables, tous types confondus.
2. **Given** le même cas, **When** l'expérimentateur lit le détail, **Then** le nombre de défauts
   retrouvés par type, additionné, égale celui de la mesure principale.
3. **Given** des réactions localisées, **When** le protocole est lancé, **Then** la mesure
   localisée principale porte aussi sur tous les défauts.
4. **Given** un besoin de comparer avec d'anciens chiffres, **When** l'expérimentateur demande
   la corrosion comme mesure principale, **Then** il obtient les chiffres de l'ancien protocole.

---

### User Story 2 - Lire des rapports qui ne prétendent pas plus qu'ils ne savent (Priority: P2)

Les rapports ne parlent plus de « fausses alarmes » mais de tuiles sans annotation signalées,
et rappellent ce que cela veut dire : la part de surface que le détecteur demande de regarder,
dont une partie porte de vrais défauts non annotés.

**Why this priority**: sans expert, appeler « fausse » une alerte hors annotation serait une
affirmation invérifiable.

**Independent Test**: produire un rapport et vérifier qu'il n'emploie plus « fausse alarme » pour
ses mesures, et qu'il explique le sens du taux.

**Acceptance Scenarios**:

1. **Given** un résultat, **When** le rapport est produit, **Then** le taux est nommé « part des
   tuiles sans annotation signalées » et son sens est expliqué en tête.
2. **Given** un résultat, **When** le rapport est produit, **Then** la mesure principale est
   présentée comme la part des défauts connus retrouvés, sans mention de type.

---

### Edge Cases

- Un type de défaut n'a que très peu d'exemples : il compte dans la mesure principale comme les
  autres ; la mention d'effectif faible ne s'applique qu'à son détail.
- Un défaut annoté avec une classe inattendue : il compte comme un défaut.
- Des résultats produits avant ce changement : ils sont recalculés ; les anciens chiffres
  restent consultables dans le journal.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: La mesure principale MUST porter sur tous les défauts annotés mesurables, tous
  types confondus (remplace FR-009 de 002).
- **FR-002**: La mesure localisée principale MUST porter sur les mêmes défauts.
- **FR-003**: Le détail par type MUST rester disponible, y compris le regroupement « corrosion »,
  et la somme des défauts retrouvés par type MUST égaler la mesure principale.
- **FR-004**: L'expérimentateur MUST pouvoir demander un autre groupe comme mesure principale,
  pour comparer avec d'anciens résultats.
- **FR-005**: Les rapports MUST nommer le taux « part des tuiles sans annotation signalées » et
  expliquer qu'une alerte hors annotation n'est pas forcément une erreur.
- **FR-006**: Le résultat MUST indiquer quel groupe sert de mesure principale.
- **FR-007**: Toutes les autres règles (seuil par scan, défauts écartés, mesure localisée,
  refus, reproductibilité) MUST rester inchangées.

### Key Entities

- **Groupe « tous »** : l'ensemble des défauts annotés mesurables, sans distinction de type.
- **Part des tuiles sans annotation signalées** : nouveau nom du taux lu sur les tuiles sans
  défaut annoté d'un scan.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sur un cas fabriqué à plusieurs types, la mesure principale compte tous les
  défauts mesurables et égale la somme des détails par type.
- **SC-002**: En demandant la corrosion comme mesure principale, les chiffres sont identiques à
  ceux d'avant ce changement.
- **SC-003**: Aucun rapport produit n'emploie « fausse alarme » pour désigner une de ses mesures.
- **SC-004**: Les méthodes déjà mesurées sont réévaluées et le journal donne leurs chiffres sur
  tous les défauts.
- **SC-005**: Un détecteur appris sur tous les types de défauts est mesuré et comparé au
  détecteur appris sur la corrosion seule.

## Assumptions

- Les zones annotées sont tenues pour de vrais défauts, quel que soit leur type, y compris la
  classe `unknown`.
- Sur les données actuelles, 206 défauts sont mesurables sur 9 panneaux ; 63 sont écartés avec
  le scan `F_1-03`, qui n'a pas de tuile sans annotation utilisable.
- Les noms de champs du fichier de résultats ne changent pas ; seul le vocabulaire des rapports
  et des messages change.
- La distinction des types de défauts est hors périmètre pour l'instant.
