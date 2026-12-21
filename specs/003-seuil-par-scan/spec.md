# Feature Specification: Seuil d'évaluation par scan

**Feature Branch**: `003-seuil-par-scan`

**Created**: 2026-12-21

**Status**: Draft

**Input**: User description: "Corriger le protocole d'évaluation pour comparer chaque défaut aux tuiles saines de son propre scan, et non à celles d'un autre scan du même lot."

## Contexte

Le protocole 002 détermine un seuil par lot, sur toutes les tuiles saines du lot. Or un lot
peut réunir plusieurs scans d'un même panneau, et un scan peut porter des défauts sans avoir
aucune tuile saine. Ses défauts sont alors comparés aux tuiles saines d'un autre scan, dont
l'aspect diffère : la mesure reflète en partie la différence entre scans, pas la détection.

Constat sur les données actuelles : le scan `F_1-03` porte 51 des 206 défauts de corrosion et
n'a aucune tuile saine. Dans le lot `F_1`, la séparation mesurée au sein du seul scan qui a des
tuiles saines est de 0,78, alors que le lot entier affichait 0,95.

Cette fonctionnalité modifie les exigences FR-008, FR-010 et FR-012 de la spécification 002.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Mesurer chaque défaut contre son propre scan (Priority: P1)

L'expérimentateur évalue un détecteur et obtient une mesure où chaque défaut est comparé aux
seules tuiles saines du scan où il a été annoté. Le résultat par lot, par panneau et au total
est la somme de ces comparaisons par scan.

**Why this priority**: c'est la correction elle-même ; sans elle, la mesure principale est
faussée dès qu'un lot mélange plusieurs scans.

**Independent Test**: fabriquer un lot de deux scans dont les scores ne sont pas à la même
échelle, et vérifier que le résultat de chaque scan est celui qu'on obtiendrait en l'évaluant
seul.

**Acceptance Scenarios**:

1. **Given** un lot de deux scans, **When** tous les scores d'un des scans sont multipliés par
   une constante positive, **Then** aucun chiffre ne change.
2. **Given** un scan dont tous les scores sont plus élevés que ceux de l'autre scan du lot,
   **When** le protocole est lancé, **Then** ses défauts ne sont pas comptés comme retrouvés du
   seul fait de cet écart.
3. **Given** un lot d'un seul scan, **When** le protocole est lancé, **Then** le résultat est
   identique à celui du protocole 002.
4. **Given** un résultat, **When** l'expérimentateur le lit, **Then** il trouve, pour chaque
   scan, le nombre de tuiles saines, de défauts, de défauts retrouvés et le taux de fausses
   alarmes réellement atteint.

---

### User Story 2 - Savoir ce qui n'a pas pu être mesuré (Priority: P2)

Quand un scan porte des défauts mais trop peu de tuiles saines pour fixer un seuil, ses défauts
sont retirés de la mesure et le résultat dit clairement combien, de quelles classes et de quels
scans.

**Why this priority**: retirer des défauts change le dénominateur de tous les chiffres ; le
taire serait trompeur.

**Independent Test**: évaluer un cas où un scan n'a aucune tuile saine et vérifier que ses
défauts apparaissent dans un décompte séparé, pas dans la mesure.

**Acceptance Scenarios**:

1. **Given** un scan sans tuile saine, **When** le protocole est lancé, **Then** ses défauts ne
   comptent ni comme retrouvés ni comme manqués, et figurent dans le décompte des défauts non
   mesurables, par classe et par scan.
2. **Given** des défauts non mesurables, **When** le rapport est produit, **Then** la mesure
   principale indique en tête sur combien de défauts elle repose et combien ont été écartés.
3. **Given** un lot dont aucun scan n'est mesurable, **When** le protocole est lancé, **Then**
   le lot est signalé non évaluable et exclu des moyennes.

---

### Edge Cases

- Un scan a des tuiles saines mais aucun défaut : ses fausses alarmes comptent dans le taux
  atteint du lot.
- Un scan a moins de tuiles saines que le minimum requis : il est traité comme non mesurable.
- Un lot contient un scan mesurable et un scan non mesurable : le lot est évalué sur le premier
  seulement, et le second est signalé.
- Les alarmes sur tuiles non vérifiées ne peuvent plus être comptées : ces tuiles
  appartiennent à des scans sans tuile saine, donc sans seuil. Le rapport indique combien de
  tuiles non vérifiées avaient un score et précise qu'elles ne sont pas mesurées.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Le seuil MUST être déterminé séparément pour chaque scan, à partir des seules
  tuiles saines de ce scan (remplace FR-008 de 002).
- **FR-002**: Un défaut MUST être comparé au seuil du scan sur lequel il est annoté.
- **FR-003**: Un scan MUST être tenu pour non mesurable s'il a moins de tuiles saines qu'un
  minimum paramétrable (100 par défaut).
- **FR-004**: Les défauts des scans non mesurables MUST être exclus de toutes les mesures et
  rapportés à part, par classe et par scan.
- **FR-005**: Les résultats par panneau, par lot et au total MUST être obtenus en additionnant
  les défauts et les défauts retrouvés des scans mesurables (précise FR-010 de 002).
- **FR-006**: Le taux de fausses alarmes atteint d'un lot MUST être le rapport entre les
  fausses alarmes et les tuiles saines de ses scans mesurables.
- **FR-007**: Le résultat MUST donner le détail par scan : tuiles saines, défauts par classe,
  seuils, fausses alarmes, taux atteint, séparation globale.
- **FR-008**: La séparation globale MUST être calculée par scan ; celle d'un lot est la moyenne
  de ses scans mesurables ayant au moins une tuile de la classe.
- **FR-009**: Le décompte des alarmes sur tuiles non vérifiées est supprimé ; le nombre de
  tuiles non vérifiées ayant un score reste indiqué (remplace FR-012 de 002).
- **FR-010**: Toutes les autres exigences de 002 (vérifications, refus, invariance,
  reproductibilité, absence d'écriture dans les données) MUST rester satisfaites.

### Key Entities

- **Scan** (acquisition) : unité de détermination du seuil. Caractérisé par ses tuiles saines,
  ses défauts, son caractère mesurable ou non.
- **Défaut non mesurable** : défaut annoté sur un scan non mesurable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sur un cas fabriqué à deux scans d'échelles différentes, le résultat de chaque
  scan est identique à son évaluation isolée.
- **SC-002**: Sur un cas à un seul scan par lot, les chiffres sont identiques à ceux du
  protocole 002.
- **SC-003**: 100 % des défauts annotés sont soit dans la mesure, soit dans le décompte des
  défauts non mesurables ; les deux totaux figurent dans le rapport.
- **SC-004**: Les quatre méthodes déjà mesurées sont réévaluées, et le journal des expériences
  donne les anciens et les nouveaux chiffres.
- **SC-005**: Une réévaluation reste sous 10 secondes.

## Assumptions

- Un scan annoté dont l'annotation est signalée « incomplète possible » n'a pas de tuile
  saine : c'est le choix prudent du socle 001, inchangé ici. Conséquence sur les données
  actuelles : les 51 défauts de corrosion de `F_1-03` sortent de la mesure, qui repose sur 155
  défauts au lieu de 206.
- Ce choix du socle est discutable : `F_1-03` a été annoté deux fois, et c'est probablement le
  scan le mieux annoté. Le reconsidérer relève du socle 001 et d'une confirmation de
  l'utilisateur, pas de cette fonctionnalité.
- Le minimum de 100 tuiles saines garantit qu'au moins une fausse alarme est autorisée à 1 %.
- Les résultats produits avec le protocole 002 deviennent obsolètes et sont recalculés.
