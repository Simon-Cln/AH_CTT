# Étude : ce que font les sites primés, relevé dans leur code

Relevé le 2026-12-21 dans le navigateur, en lisant les styles calculés, les polices chargées et
les feuilles de style de cinq sites. Seules des règles de conception en sont tirées ; aucun
fichier, aucune police, aucune image n'en est repris.

| Site | Écritures | Tailles relevées | Courbes et durées | Ce qui fait le style |
|---|---|---|---|---|
| landonorris.com (site de l'année Awwwards 2025) | Mona Sans variable (200 à 900), une écriture manuscrite pour les accents | titres 38 px en capitales grasses, texte 17,01 px (taille liée à la largeur d'écran) | `cubic-bezier(0.19, 1, 0.22, 1)` et `(0.65, 0.05, 0, 1)` ; 0,2 s et 0,6 s | défilement adouci, 21 canevas, une seule couleur vive sur fond clair |
| immersive-g.com | serif étroite serrée, capitales minuscules très espacées | grand titre contre 10 px | compteur d'ouverture de 0 à 100 | fond gris clair `#E8E8E8`, presque rien à l'écran |
| teenage.engineering | police maison très maigre (graisses 100 et 300) | texte courant à 40 px | `cubic-bezier(0.3, 0, 0.2, 1)` | fond `#E5E5E5`, pictogrammes en aplats, aucun cadre |
| rauno.me | grotesque à 85 px, chasse fixe pour les détails | 85 px contre 11 px | `cubic-bezier(.2, .8, .2, 1)` | un seul disque jaune en aplat, lignes décalées, curseur en croix, graduations en guise de menu |
| obys.agency | police maison | texte à 11,2 px, interlettrage −0,01 em, tailles en fractions de largeur d'écran | `cubic-bezier(0.19, 1, 0.22, 1)` et `(0.16, 1, 0.3, 1)` | noir et blanc strict, grille d'images |

## Règles retenues

1. **Une écriture qui a une raison d'être**, jamais celle par défaut. Ici : le pochoir des
   marquages de tôle (Big Shoulders Stencil) et B612, la police conçue pour les écrans de
   cockpit d'Airbus, en texte et en chasse fixe. Toutes sous licence libre (OFL).
2. **Très grand contre très petit** : jusqu'à 400 px à côté de 10 px, sans taille moyenne.
3. **Tailles liées à la largeur d'écran** pour les titres.
4. **Deux durées, une courbe** : 0,2 s pour répondre à un geste, 0,6 s pour un changement
   d'état, 1,2 s pour ce qui se découvre ; sortie exponentielle `cubic-bezier(0.19, 1, 0.22, 1)`,
   aller-retour `cubic-bezier(0.65, 0.05, 0, 1)`.
5. **Des filets, pas des cartes** : traits d'un pixel à l'encre, aucun coin arrondi, aucune ombre.
6. **Un seul aplat de couleur**, grand et franc.
7. **Le texte se découvre derrière un masque** (il monte dans une fenêtre), pas en fondu.
8. **Un compteur d'ouverture** qui compte quelque chose de vrai (ici, les scans).

## Décisions techniques

- **Taches** : la carte de réponse est interpolée entre les centres des cases dans le programme
  graphique ; un bruit léger déforme le bord ; le cœur des taches fortes est plus sombre. Essai
  écarté : mêler la valeur de la case à l'interpolation redonnait des carrés.
- **Lampe rasante** : la pièce est dessinée sur un canevas ordinaire (option `drawer: "canvas"`
  d'OpenSeadragon), relu comme texture ; la pente de luminosité est éclairée depuis le curseur.
- **Planche contact** : route `crop.jpg`, lue dans le niveau réduit le plus proche.
- **Écriture des plans (ISO 3098)** envisagée puis écartée : pas de version embarquable trouvée.

## En-tête et pied de page (relevé le 2026-12-21)

| Site | En-tête | Pied de page |
|---|---|---|
| basement.studio | fixe, 36 px de haut, transparent ; marque à gauche, sections au centre avec leur nombre en exposant, état à droite | 727 px de haut, noir ; mot géant sur toute la largeur, filet, sections en grand, mentions en petit à droite |
| landonorris.com | marque à gauche, deux boutons à droite | plein écran, couleur inversée ; une phrase, deux colonnes de liens en capitales, bandeau défilant de logos, barre de mentions |
| rauno.me | une rangée de graduations en guise de menu | un bloc dans la couleur d'accent, une liste de phrases courtes |

Retenu : barre fine à trois zones avec compte en exposant, qui s'efface en descendant ; pied de
page plein écran inversé avec bandeau défilant (les noms de panneaux), colonnes sous filets,
mot géant et barre de mentions.
