# Research: Seuil d'évaluation par scan

## R1. Unité du seuil

**Decision** : le seuil est déterminé par scan (acquisition), avec la règle inchangée de
002 R1, appliquée aux tuiles saines du scan.

**Rationale** : deux scans d'un même panneau diffèrent par le format, l'éclairage, la netteté.
Un détecteur peut donner des scores plus élevés à tout un scan ; comparer ses défauts aux
tuiles saines d'un autre scan mesure alors cet écart. Constat (journal, 2026-12-21) : dans le
lot `F_1`, séparation de 0,95 au niveau du lot contre 0,78 au sein du seul scan mesurable.

**Alternatives considered** : normaliser les scores par scan avant un seuil par lot (suppose
que les distributions ne diffèrent que par l'échelle) ; garder le seuil par lot et seulement
signaler les lots mixtes (laisse le chiffre faux).

## R2. Scans non mesurables

**Constats** (socle actuel) : 16 scans annotés. 15 ont de 430 à 1 307 tuiles saines. `F_1-03`
en a 0 : son annotation est signalée « incomplète possible », donc ses tuiles sans défaut sont
« non vérifiées ». Il porte 63 défauts, dont 51 de corrosion sur 206.

**Decision** : un scan est mesurable s'il a au moins 100 tuiles saines (`min_healthy`,
paramétrable). Les défauts des autres scans sont exclus des mesures et décomptés par classe et
par scan.

**Rationale** : sans tuiles saines du même scan, il n'existe pas de seuil légitime. 100 tuiles
garantissent une fausse alarme autorisée à 1 %.

**Alternatives considered** : utiliser les tuiles non vérifiées du scan comme population de
comparaison (elles peuvent contenir des défauts non annotés ; possible plus tard comme mesure
indicative séparée) ; lever le signalement de `F_1-03` (relève du socle 001 et d'une
confirmation de l'utilisateur).

## R3. Agrégation

**Decision** : `retrouvés` et `défauts` sont additionnés sur les scans mesurables pour donner
le panneau, le lot et le total. Le taux de fausses alarmes atteint d'un lot est la somme des
fausses alarmes divisée par la somme des tuiles saines de ses scans mesurables. La moyenne et
l'écart entre lots portent sur les lots ayant au moins un défaut mesurable de la classe.

## R4. Séparation globale

**Decision** : calculée par scan (tuiles de la classe contre tuiles saines du même scan).
Celle d'un lot est la moyenne simple de ses scans mesurables ayant au moins une tuile de la
classe.

**Rationale** : même raison que R1 ; une séparation calculée en mélangeant deux scans mesure
aussi leur différence.

## R5. Tuiles non vérifiées

**Decision** : le décompte des alarmes sur tuiles non vérifiées est supprimé. Le nombre de
tuiles non vérifiées ayant un score reste indiqué par lot.

**Rationale** : par construction du socle, une tuile non vérifiée appartient à un scan sans
tuile saine, donc sans seuil.
