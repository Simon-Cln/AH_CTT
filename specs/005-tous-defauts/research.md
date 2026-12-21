# Research: Tous les défauts, sans distinction de type

## R1. Le groupe « tous »

**Decision** : `classes` reçoit une entrée `tous`, calculée comme les autres sur l'ensemble des
défauts mesurables. `main` et `localized.main` sont tirés du groupe désigné par `main_group`,
`tous` par défaut. Le résultat consigne `protocol.main_group`.

**Rationale** : aucune règle nouvelle ; la somme des défauts retrouvés par type égale celle du
groupe `tous` puisqu'un défaut a un seul type.

**Alternatives considered** : fusionner toutes les classes en amont et supprimer le détail
(perd une information utile et la comparabilité avec les résultats passés).

## R2. Effectifs

**Constats** : 269 défauts annotés, dont 206 mesurables sur 9 panneaux ; 63 sont écartés avec
`F_1-03`. Par type, parmi les mesurables :

| Type | Mesurables |
|---|---|
| corrosion (avec `pit_corrosion`) | 155 |
| `dark_spots` | 29 |
| `scratch` | 12 |
| `abrasion` | 8 |
| `indent` | 1 |
| `unknown` | 1 |

## R3. Vocabulaire

**Decision** : dans les rapports et les messages, « fausses alarmes » devient « tuiles sans
annotation signalées », et le taux « part des tuiles sans annotation signalées ». Les champs du
fichier de résultats (`fa_rate`, `false_alarms`, `fa_achieved`) gardent leur nom.

**Rationale** : l'annotation ne couvre que les plus gros défauts et personne ne peut certifier
le reste ; le taux mesure une charge d'inspection, pas un taux d'erreur. Renommer les champs
casserait la lecture des résultats existants sans rien apporter.

## R4. Apprendre sur tous les types

**Decision** : `probe_dino.py --target all` prend comme positifs les cases de tous les défauts
annotés, avec la pondération par défaut. `--target corrosion` reste le comportement précédent.

**Rationale** : la cible d'apprentissage doit correspondre à la cible mesurée ; 269 défauts
positifs au lieu de 206.
