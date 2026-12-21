# Feature Specification: Une liste de zones lisible

**Feature Branch**: `007-zones-lisibles`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Raccourcir la liste des zones : fusionner les zones proches, fixer une taille minimale, pour qu'un inspecteur puisse la parcourir."

## Contexte

L'outil de détection (006) regroupe en zones les cases signalées qui se touchent. Sur un vrai
scan, cela donne 751 zones pour 1 % de surface signalée, dont 407 ne font qu'une case : un même
amas de défauts est éclaté en dizaines de lignes, et la liste ne se parcourt pas.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Parcourir une liste courte (Priority: P1)

L'inspecteur obtient une liste où les cases signalées proches les unes des autres forment une
seule zone, et où les zones trop petites ne figurent pas. La liste reste classée de la plus
suspecte à la moins suspecte.

**Why this priority**: sans cela, la liste n'est pas utilisable.

**Independent Test**: sur un scan fabriqué avec un amas de taches voisines et une tache isolée
minuscule, la liste contient une seule zone pour l'amas, et pas la tache minuscule.

**Acceptance Scenarios**:

1. **Given** plusieurs cases signalées séparées par moins que la distance de regroupement,
   **When** l'outil est lancé, **Then** elles forment une seule zone dont la boîte les englobe
   toutes.
2. **Given** une zone plus petite que la taille minimale, **When** l'outil est lancé, **Then**
   elle ne figure pas dans la liste.
3. **Given** deux groupes de cases plus éloignés que la distance de regroupement, **When**
   l'outil est lancé, **Then** ils restent deux zones.

---

### User Story 2 - Savoir ce qui a été écarté (Priority: P2)

Rien n'est caché : les cases des zones écartées restent visibles sur la carte, et le résumé dit
combien de zones et de cases n'ont pas été listées, avec les réglages utilisés. L'inspecteur
peut retrouver la liste complète en changeant les réglages.

**Why this priority**: un petit défaut isolé peut ne faire qu'une case ; l'écarter en silence
serait trompeur.

**Independent Test**: vérifier que le nombre de cases listées plus le nombre de cases écartées
égale le nombre de cases signalées, et que des réglages neutres redonnent l'ancienne liste.

**Acceptance Scenarios**:

1. **Given** des zones écartées, **When** l'inspecteur lit le résumé, **Then** il y trouve leur
   nombre, le nombre de cases concernées et les réglages.
2. **Given** des zones écartées, **When** l'inspecteur regarde la carte, **Then** leurs cases y
   sont en rouge, sans cadre ni numéro.
3. **Given** une distance de regroupement nulle et une taille minimale d'une case, **When**
   l'outil est lancé, **Then** la liste est celle d'avant ce changement.

---

### Edge Cases

- Toutes les zones sont plus petites que la taille minimale : la liste est vide, le résumé le
  dit, la carte montre les cases.
- Une distance de regroupement très grande : tout forme une seule zone.
- Des réglages invalides (négatifs, taille minimale nulle) : refus, rien n'est produit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: L'outil MUST regrouper en une seule zone les cases signalées dont l'écart ne
  dépasse pas une distance de regroupement paramétrable.
- **FR-002**: L'outil MUST écarter de la liste les zones qui comptent moins de cases qu'une
  taille minimale paramétrable.
- **FR-003**: Le score, la surface et le nombre de cases d'une zone MUST ne porter que sur ses
  cases signalées ; sa boîte MUST les englober toutes.
- **FR-004**: Le résumé MUST indiquer la distance de regroupement, la taille minimale, le
  nombre de zones écartées et le nombre de cases qu'elles contiennent.
- **FR-005**: La carte MUST continuer à montrer toutes les cases signalées ; seules les zones
  listées sont encadrées et numérotées.
- **FR-006**: Avec une distance nulle et une taille minimale d'une case, la liste MUST être
  identique à celle d'avant ce changement.
- **FR-007**: La surface signalée et le seuil MUST rester inchangés par ces réglages.
- **FR-008**: Des réglages invalides MUST être refusés sans rien produire.

### Key Entities

- **Distance de regroupement** : écart maximal, en pixels du scan, entre deux cases signalées
  d'une même zone.
- **Taille minimale** : nombre de cases signalées en dessous duquel une zone n'est pas listée.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sur le scan de référence (`C_6`, 1 % de surface signalée), la liste compte au
  moins cinq fois moins de zones qu'avant.
- **SC-002**: Cases listées plus cases écartées égalent les cases signalées, sur tout scan.
- **SC-003**: Avec les réglages neutres, la liste est identique à celle d'avant.
- **SC-004**: Les dix premières zones de la liste recouvrent les dix premières de l'ancienne.

## Assumptions

- Réglages par défaut : regroupement jusqu'à 128 px (quatre cases) et taille minimale de
  2 cases. Ils ont été choisis sur le scan de référence parmi quatre couples essayés : 64 px et
  2 cases (205 zones), 128 px et 2 cases (119 zones, 1,2 % des cases écartées), 128 px et
  4 cases (64 zones, 3,3 %), 64 px et 4 cases (99 zones, 6,1 %).
- Un défaut isolé d'une seule case (32 px) n'est plus listé par défaut ; il reste visible sur la
  carte et compté dans le résumé. Ce compromis privilégie une liste parcourable.
- Le classement reste fondé sur la réponse la plus forte de la zone.
