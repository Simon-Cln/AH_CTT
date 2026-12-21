# Spécification : direction artistique « Rotor »

**Dossier** : `specs/010-direction-rotor` · **Créée le** : 2026-12-21 · **État** : réalisée
**Retour de l'utilisateur sur 009** : le rouge et le pochoir font affiche de film ; les carrés
témoins et le dessin d'ensemble font encore « déjà vu » ; les fonctions sont très bonnes mais on
s'y perd — trop de texte, trop de touches affichées. Demande : une direction plus poussée, qui
évoque l'hélicoptère, sobre à l'affichage même si la technique est riche ; refaire aussi l'en-tête
et le pied de page.
**Choix de l'utilisateur** : direction « Rotor » ; orange haute visibilité, sur la pièce seulement.

## Ce qui ne change pas

Taches continues, rideau de comparaison avec l'annotateur, planche contact, lampe rasante, pied à
coulisse, ronde d'inspection, tracé de la réponse, relecture du balayage, crépitement. Zones et
mesures restent celles de `defects-detect`.

## Exigences

- **EF-001** La couleur vive n'apparaît que sur ce que le détecteur signale : taches et cercles
  sur la pièce, numéros de zone, tracé au-dessus du seuil. Jamais dans un titre, un bouton, un
  décor.
- **EF-002** Le rotor est le motif du site : figure d'ouverture, marque, témoin de travail
  pendant le contrôle. Sur l'accueil il tourne au ralenti et accélère avec le défilement.
- **EF-003** Les outils tiennent dans une seule barre de pictogrammes ; leur nom et leur touche
  n'apparaissent qu'au survol ou au clavier.
- **EF-004** Les volets ne portent que des chiffres et des libellés. Toute explication (clavier,
  lecture des résultats) est dans une aide unique, ouverte par « ? ».
- **EF-005** Restent visibles sans ouvrir l'aide : l'avertissement « panneau vu à
  l'apprentissage » et le compte des annotations recoupées.
- **EF-006** En-tête : du texte seul, sans barre ni cadre. Pied de page : clair, colonnes sous
  filet, une ligne géante avec le rotor.
- **EF-008** (ajout du 2026-12-21, après retour : « le texte en gros et le rotor de l'accueil ne
  vont pas, l'enchaînement des scans peut être mieux pensé ») L'accueil tient en un écran : à
  gauche un index des panneaux en tableau de texte (scans, contrôlés, annotations), à droite les
  scans du panneau survolé en bandes couchées. Ni titre géant ni grand rotor. Principe relevé
  sur la page des projets de locomotive.ca.
- **EF-009** (ajouts du 2026-12-21) L'accueil s'ouvre sur une phrase et une planche vivante :
  une pièce déjà contrôlée sur toute la largeur, le tracé de la réponse aligné dessous, et les
  six zones les plus suspectes reliées par des filets à leur emplacement. Le trait de contrôle
  passe en boucle et suit la souris au survol. Aucun bloc d'explication numéroté (essayé puis
  retiré : jugé « déjà vu »). L'index des pièces, en dessous, est inchangé.
- **EF-010** En-tête : marque, sections avec leur compte, voyant du détecteur, heure, filet
  d'avancement dans la page. Pied de page : colonnes sous filet, ligne géante défilante qui
  ramène en haut.
- **EF-011** Le README montre une démonstration animée, enregistrée sur une pièce factice : les
  scans réels ne sont jamais publiés.
- **EF-007** Rien hors de `127.0.0.1` ; clavier et « réduire les animations » respectés.
