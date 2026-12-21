# Research: Interface d'inspection

## R1. Afficher des scans de 700 millions de pixels

**Decision** : OpenSeadragon, alimenté par des morceaux de 512 px que le serveur découpe dans
une pyramide de niveaux (chaque niveau est le précédent réduit de moitié par moyenne). La
pyramide d'un scan est construite à sa première ouverture et conservée dans
`data/processed/web/pyramid/`. Les niveaux les plus réduits viennent des versions réduites déjà
en cache, donc la pièce s'affiche avant que la pyramide soit prête.

**Rationale** : outil conçu pour cet usage, qui ne charge que ce qui est visible ; choisi par
l'utilisateur. Construire les niveaux par moyennes successives est rapide et sans dépendance.

**Alternatives considered** : rendu sur mesure avec PixiJS (liberté totale, mais chargement des
morceaux et caméra à écrire) ; pré-découper tous les morceaux en fichiers (des dizaines de
milliers de fichiers par scan).

## R2. Montrer l'analyse pendant qu'elle se fait

**Decision** : l'analyse tourne dans un fil du serveur. `response_map` appelle une fonction à
chaque lot de tuiles ; le serveur diffuse ces lots au navigateur par un flux d'événements
(`text/event-stream`). Le site écrit chaque lot dans une texture et la couche WebGL l'affiche.

**Rationale** : un flux à sens unique suffit, il est natif dans le navigateur et se reconnecte
seul. Les tuiles sont traitées bande par bande, donc l'avancement suit naturellement la pièce
dans le sens où elle a été balayée.

**Alternatives considered** : interroger le serveur à intervalles (saccadé) ; WebSocket (deux
sens, inutile ici).

## R3. Le réglage en direct

**Decision** : deux niveaux. Le navigateur détient la carte de réponse et compare chaque case au
seuil dans la couche WebGL : l'affichage suit le curseur à chaque image. Le serveur recalcule
seuil et zones pour la part demandée à partir de la carte conservée et des valeurs triées une
fois ; le site le lui demande pendant le geste.

**Rationale** : garantit des zones identiques à la commande (une seule implémentation), tout en
donnant une réponse visuelle immédiate.

## R4. Regrouper les zones vite

**Decision** : `find_zones` passe à `scipy.ndimage`. Deux cases sont liées si leur écart, en
cases, ne dépasse pas `r` en ligne et en colonne : on élargit le masque par une fenêtre de côté
`r`, on étiquette les composantes en comptant aussi les contacts par un coin, puis on ramène les
étiquettes aux seules cases signalées. À `r = 0`, étiquetage par les côtés.

**Rationale** : deux fenêtres de côté `r` se recouvrent ou se touchent exactement quand leurs
cases sont à `r` au plus : le résultat est celui du parcours de 007, en quelques millisecondes.
Les tests de 006 et 007 restent la référence.

## R5. Enchaînements et animations

**Decision** : GSAP pour les enchaînements (lignes de temps), les transitions natives CSS pour
les états simples. Chaque animation a une fonction : avancement (balayage), position
(déplacement de caméra), changement de réglage (naissance et fusion des zones), hiérarchie
(ordre d'apparition). Durées et courbes sont définies une fois dans `motion.ts` ; avec la
réduction des animations, toutes les durées passent à zéro.

**Sources consultées** : GSAP est décrit comme la référence pour les enchaînements complexes et
gratuit, modules compris ; Motion comme le choix courant pour les micro-interactions React ; les
transitions natives du navigateur pour les cas simples. La liste des lauréats Awwwards 2025 n'a
donné que des noms, sans description exploitable : aucune décision ne s'appuie dessus.

## R6. Identité

**Decision** : voir [contracts/design.md](./contracts/design.md). Fond clair gris aluminium,
neutres légèrement chauds, une seule couleur (orange minium) réservée à ce que le détecteur
signale et à la marque. Polices IBM Plex Sans et IBM Plex Mono, embarquées.

**Rationale** : le minium est l'apprêt antirouille : la couleur dit le sujet. La réserver au
signalement fait qu'à l'écran, tout ce qui est orange mérite un regard. Plex est une police
d'ingénierie, lisible en petit corps pour les coordonnées.

## R7. Tout en local

**Decision** : serveur lié à `127.0.0.1` ; site construit en fichiers statiques servis par ce
serveur ; polices et bibliothèques installées depuis le registre au moment de la construction,
puis embarquées. Aucune ressource n'est chargée depuis un autre hôte à l'exécution.
