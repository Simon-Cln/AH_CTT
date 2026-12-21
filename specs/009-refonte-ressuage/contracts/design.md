# Contrat de conception : ressuage numérique

Remplace la partie « identité » de `specs/008-interface-inspection/contracts/design.md`. Les
règles de fond de 008 restent : tout sur le poste, une seule couleur vive, rien ne rebondit.

## Jetons

| Jeton | Valeur | Rôle |
|---|---|---|
| `--craie` | `#EDEBE6` | fond de page : le révélateur |
| `--papier` | `#F6F5F1` | fiches et règle |
| `--revelateur` | `#F4F3EF` | voile blanc déposé sur la pièce |
| `--trait` | `#CFCCC3` | filets secondaires |
| `--encre` | `#121211` | texte, filets principaux |
| `--encre-2` | `#6E6B63` | texte secondaire |
| `--penetrant` | `#D4002A` | **la** couleur : ce que le détecteur signale |
| `--penetrant-fonce` | `#8F0019` | cœur des taches fortes |

## Écritures

| Rôle | Police | Usage |
|---|---|---|
| Marquage | Big Shoulders Stencil, graisses 700 à 800, capitales | titre, noms de panneau et de scan, numéros de zone, grands chiffres |
| Texte | B612 | phrases |
| Mesures | B612 Mono, 8,5 à 12 px, capitales espacées pour les libellés | tout ce qui se mesure |

Tailles : de `clamp(84px, 19.2vw, 400px)` pour le titre à 8,5 px pour les graduations.

## Mouvement

| Moment | Ce qui bouge | Durée, courbe |
|---|---|---|
| Arrivée | le compteur monte jusqu'au nombre de scans, puis le volet noir se retire vers le haut | 1,1 s puis 1 s, aller-retour |
| Titre | chaque ligne monte derrière un masque ; la tache rouge grossit | 1,2 s et 1,6 s, sortie exponentielle |
| Panneaux | marquage puis bandes, à l'entrée dans l'écran, décalés de 70 ms | 1,2 s |
| Survol d'une bande | filet rouge qui se tire, image qui avance | 0,6 s et 1,2 s |
| Ouverture | la bande s'envole et devient la pièce | 0,7 s |
| Contrôle | le trait dépose le révélateur ; le rouge ressort sur 220 px derrière lui | au rythme du calcul |
| Fin de contrôle | cercles tracés à la main dans l'ordre des rangs ; tirages de la planche contact | 0,9 s chacun, décalés de 22 ms |
| Réglage | les taches grandissent ou se rétractent, le tracé rougit au-dessus du seuil | immédiat |
| Lampe rasante | le faisceau s'allume autour du curseur, le reste s'assombrit | 0,6 s |
| Ronde | la caméra passe à la zone suivante | toutes les 3,4 s |

Avec « réduire les animations » : tout est immédiat, le compteur ne joue pas.

## Clavier

`↓` `↑` zone suivante, précédente · `Échap` pièce entière · `H` taches et cercles ·
`R` révélateur · `A` annotations (superposées, puis en rideau, puis masquées) · `L` lampe rasante ·
`M` pied à coulisse · `Espace` ronde d'inspection · `S` crépitement.

## Deux mains, deux matières

Le détecteur écrit en rouge (taches, cercles au crayon gras, numéros). L'annotateur écrit à la
craie : trait blanc sur ombre d'encre. Le rouge ne sert jamais aux annotations.
