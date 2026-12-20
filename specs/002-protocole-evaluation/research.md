# Research: Protocole d'évaluation

## R1. Détermination du seuil dans un lot

**Decision** : une tuile est en alarme si son score dépasse strictement le seuil. Pour un taux
de fausses alarmes demandé `r` et un lot ayant `N` tuiles saines, le nombre d'alarmes autorisé
est `n = floor(r x N)` et le seuil est le `(n+1)`-ième score sain le plus élevé. Au plus `n`
tuiles saines le dépassent, ex æquo compris. Le taux réellement atteint (`alarmes / N`) est
toujours rapporté. Si `n = N`, toutes les tuiles sont en alarme.

**Rationale** : le taux demandé n'est jamais dépassé, les ex æquo sont traités sans tirage au
sort, un détecteur parfait retrouve tout même quand aucune fausse alarme n'est autorisée, et la
règle ne dépend que de l'ordre des scores (invariance à toute transformation strictement
croissante, FR-015).

**Alternatives considered** : quantile interpolé (peut dépasser le taux demandé et dépend de
l'échelle des scores) ; départage aléatoire des ex æquo (non reproductible sans graine
supplémentaire).

## R2. Lecture du taux de fausses alarmes sur le lot évalué

**Decision** : le seuil d'un lot est déterminé sur les tuiles saines de ce même lot. Le rapport
précise que chaque chiffre est un point de la courbe du lot, pas un seuil fixé à l'avance.

**Rationale** : les scores de deux lots viennent de modèles différents et ne sont pas à la même
échelle ; un seuil commun n'aurait pas de sens. C'est la lecture habituelle d'une courbe
défauts retrouvés / fausses alarmes.

**Alternatives considered** : seuil réglé sur les lots d'entraînement puis appliqué au lot de
test (plus proche d'un usage réel, mais demande que le détecteur fournisse aussi des scores
sur ses tuiles d'entraînement ; à ajouter quand un détecteur sera retenu).

## R3. Agrégation

**Decision** : trois niveaux. Par lot : défauts retrouvés / défauts du lot. Entre lots : moyenne
et écart-type (à `n - 1`) sur les lots ayant au moins un défaut de la classe. Total : somme des
défauts retrouvés / somme des défauts, tous lots confondus. Le détail par panneau utilise le
seuil du lot du panneau.

**Rationale** : avec 5 lots très inégaux (60 défauts de corrosion pour l'un, 24 répartis sur
six panneaux pour un autre), la moyenne entre lots et le total disent deux choses différentes ;
la constitution demande la variabilité et les effectifs.

## R4. Courbe et séparation globale

**Decision** : la courbe est donnée sur une grille fixe de taux : 0,1 %, 0,2 %, 0,5 %, 1 %, 2 %,
5 %, 10 %, 20 %, 50 %, 100 %. La séparation globale est l'aire sous la courbe ROC au niveau
des tuiles (tuiles touchant un défaut de la classe contre tuiles saines), calculée par les
rangs avec ex æquo au rang moyen ; 0,5 = aucun pouvoir de discrimination.

**Rationale** : une grille fixe rend deux détecteurs directement comparables et le fichier de
résultats petit ; la part de défauts retrouvés y est croissante par construction (R1).

## R5. Classes

**Decision** : groupe `corrosion` = `corrosion` + `pit_corrosion` (mesure principale). Chaque
autre classe est mesurée seule. Une classe est marquée « effectif faible » si elle compte moins
de 5 défauts ou n'apparaît que sur un panneau.

**Constats** (socle 001) : corrosion 206 défauts sur 7 panneaux ; `dark_spots` 29, `scratch` 21,
`abrasion` 8, `indent` 3, `unknown` 2.

## R6. Références sans apprentissage

**Decision**

- `random` : un score uniforme par tuile, tiré avec une graine, dans l'ordre des identifiants.
- `pixels` : « part de taches sombres ». La tuile est réduite d'un facteur 4 par moyenne ; on
  retire à chaque colonne sa médiane (les nervures sont verticales) ; le score est la part de
  pixels plus sombres que `-max(8, 4 x écart robuste)`. Aucun réglage sur les annotations.

**Rationale** : la corrosion annotée apparaît surtout comme des taches sombres sur fond clair ;
ce score ne demande ni apprentissage ni annotation et se calcule en quelques minutes. Il sert
de plancher : une méthode apprise qui ne fait pas mieux n'apporte rien (principe V). Ses
paramètres sont fixés a priori et ne seront pas ajustés sur les résultats.

**Alternatives considered** : écart-type de la tuile (dominé par les bords de nervures) ;
réduction d'un facteur 2 (quatre fois plus lent pour un gain incertain sur des défauts dont la
plus petite dimension est de 34 px).

## R7. Formats et emplacement

**Decision** : scores en CSV (`tile_id,score`) ; déclaration en JSON ; résultats dans
`data/processed/evaluations/<méthode>-<découpage>/` (`results.json`, `report.md`) ; scores des
références dans `data/processed/predictions/<méthode>/`. Rien de tout cela n'est versionné.
Un résultat existant et différent n'est remplacé qu'avec `--force`.

**Rationale** : mêmes conventions que le socle (fichiers simples, écriture déterministe).
Les résultats dérivent de données non publiques ; les garder hors git évite de les publier par
mégarde.

## R8. Version du code

**Decision** : les références déclarent le commit git courant (`git rev-parse --short HEAD`),
suivi de `-modifie` si l'arbre de travail a des changements ; `inconnue` hors dépôt git.

## R9. Premières mesures (découpage `15ec7bc4d0fb`, 206 défauts de corrosion, 7 panneaux)

| Référence | À 1 % de fausses alarmes | À 5 % | Séparation globale (corrosion, par lot) |
|---|---|---|---|
| `random` (graine 0) | 11 / 206 (5,3 %) | 28 / 206 (13,6 %) | 0,45 à 0,57 |
| `pixels` | 0 / 206 (0,0 %) | 13 / 206 (6,3 %) | 0,61 à 0,84 |

Lecture :

- Le hasard retrouve plus de défauts que le taux de fausses alarmes, parce qu'un défaut touche
  plusieurs tuiles (1 159 liens pour 269 défauts) et qu'une seule suffit. Tout résultat se lit
  donc contre `random`, pas contre le taux lui-même.
- `pixels` sépare un peu mieux que le hasard en moyenne (séparation globale au-dessus de 0,6),
  mais fait moins bien aux faibles taux de fausses alarmes : ses scores les plus élevés tombent
  sur des tuiles saines. Ce score simple n'est pas un détecteur utilisable.
- Les paramètres de `pixels` n'ont pas été ajustés après ces mesures.
- Durée : références produites et évaluées en 2 min 50 s.
