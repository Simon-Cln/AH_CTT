# Contrat de conception : « Rotor » (identité en vigueur)

Remplace l'identité de `specs/009-refonte-ressuage/contracts/design.md`. Les mouvements du
contrôle (balayage, taches, cercles, rideau) décrits en 009 restent.

## Jetons

| Jeton | Valeur | Rôle |
|---|---|---|
| `--blanc` | `#F3F3F0` | fond |
| `--papier` | `#FAFAF8` | volets, barre, règle |
| `--revelateur` | `#F6F6F3` | voile sur la pièce, craie de l'annotateur |
| `--trait` | `#DCDCD7` | filets |
| `--encre` | `#17191B` | texte, rotor, état actif |
| `--encre-2` | `#7B7E82` | texte secondaire |
| `--signal` | `#FF5A00` | orange haute visibilité : **uniquement** ce que le détecteur signale |
| `--signal-fonce` | `#B23600` | cœur des taches fortes |

## Écritures

| Rôle | Police | Réglage |
|---|---|---|
| Titres, grands chiffres | Archivo variable | graisse 200, largeur 125 %, interlettrage −0,02 à −0,035 em |
| Texte, libellés | Archivo variable | graisse 400, largeur 100 %, 12 à 15 px |
| Mesures | B612 Mono | 8,5 à 11,5 px |

## Formes

Filets d'un pixel et cercles. Boutons ronds ou en pastille. Aucun carré témoin, aucune ombre,
aucun cadre épais. Un outil actif est un disque plein à l'encre.

## Le rotor

| Où | Comportement |
|---|---|
| Ouverture | prend ses tours pendant que le compte des scans monte (1,5 s), puis l'écran se referme en cercle sur lui (1,1 s) |
| Accueil | cinq pales, disque gradué ; tourne au ralenti, accélère avec le défilement |
| En-tête | marque, rotation lente |
| Contrôle en cours | tourne vite à côté du pourcentage |
| Pied de page | entre les deux mots de la ligne géante |

## En-tête et pied de page (relevé sur locomotive.ca, basement.studio, darkroom.engineering)

Retenu de locomotive.ca : un en-tête fait de texte seul — marque, sections séparées par des
virgules, état à droite — et un pied de page clair, en colonnes sous filet, terminé par une ligne
géante où un pictogramme s'insère entre les mots. De basement.studio : l'en-tête s'efface en
descendant. Écarté : le pied de page noir plein écran de 009, trop lourd pour cette direction.

## Sobriété

Barre d'outils : huit pictogrammes (taches, révélateur, annotations, lampe, pied à coulisse,
ronde, son, aide). Volets : chiffres et libellés. Aide : clavier et lecture des résultats.
