# Contrat : identité et mouvement

## Couleurs

| Jeton | Valeur | Usage |
|---|---|---|
| `--fond` | `#EEEDEA` | Fond de page, gris aluminium légèrement chaud. |
| `--surface` | `#F7F6F3` | Panneaux. |
| `--trait` | `#D4D2CC` | Filets, séparations. |
| `--encre` | `#1D1C1A` | Texte principal. |
| `--encre-2` | `#6B6963` | Texte secondaire, unités. |
| `--minium` | `#D9480F` | Ce que le détecteur signale, la marque, la sélection. Rien d'autre. |
| `--minium-fonce` | `#A63A0C` | Le même, quand il faut du contraste pour du texte. |

Aucune autre teinte. Pas de vert, pas de rouge d'erreur : une erreur se dit en toutes lettres,
à l'encre, avec un filet.

## Typographie

IBM Plex Sans pour l'interface, IBM Plex Mono pour tout ce qui se mesure (coordonnées, tailles,
scores, pourcentages), en chiffres tabulaires. Échelle : 12, 13, 15, 20, 32 px. Les libellés de
section sont en petites capitales espacées, 11 px.

## Mise en page

La pièce occupe tout l'écran. Deux colonnes étroites flottent par-dessus : à gauche les scans
puis les zones, à droite le réglage et les mises en garde. En bas, un repère d'ensemble de la
pièce, couchée, sur toute la largeur : c'est aussi la barre d'avancement de l'analyse.

## Mouvement

| Moment | Ce qui bouge | Ce que cela dit |
|---|---|---|
| Ouverture d'un scan | La vignette de la liste s'agrandit jusqu'à devenir la pièce | C'est le même objet |
| Analyse | Un trait fin orange parcourt la pièce, bande après bande ; derrière lui, la pièce passe d'estompée à nette et les réactions s'allument ; le même trait avance sur le repère du bas | Où en est le calcul, et ce qu'il trouve |
| Fin d'analyse | Les réactions au-dessus du seuil se resserrent, un cadre se trace autour de chaque groupe, les numéros s'inscrivent dans l'ordre des rangs ; la liste se remplit au même rythme | Les zones viennent des réactions |
| Choix d'une zone | La caméra recule, glisse, puis plonge ; le cadre de la zone s'épaissit à l'arrivée ; sur le repère, un curseur suit | Où est cette zone sur la pièce |
| Réglage | Les réactions s'allument ou s'éteignent sous le curseur ; les cadres naissent, grandissent, se rejoignent | Ce que change le réglage |
| Survol d'une ligne | Le cadre correspondant pulse une fois | Le lien entre liste et pièce |

Durées : 180 ms pour un retour immédiat, 450 ms pour un changement d'état, 900 à 1 400 ms pour
un déplacement de caméra selon la distance. Courbes : sortie douce pour ce qui arrive, entrée et
sortie pour la caméra. Rien ne rebondit. Avec la réduction des animations : durées nulles, pas
de balayage animé, les états se succèdent sans mouvement.
