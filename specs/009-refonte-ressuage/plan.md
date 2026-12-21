# Plan : refonte du site autour du ressuage

**Branche** : `009-refonte-ressuage` · **Spécification** : [spec.md](spec.md) · **Étude** : [research.md](research.md)

## Contexte technique

Inchangé par rapport à 008 : serveur FastAPI local, site React, OpenSeadragon, GSAP, WebGL 2.
Polices : `@fontsource-variable/big-shoulders-stencil`, `@fontsource/b612`, `@fontsource/b612-mono`
(remplacent IBM Plex). Aucune nouvelle dépendance Python.

## Constitution

- I (données brutes immuables et confidentielles) : la route d'extrait lit seulement ; rien ne
  sort du poste. Conforme.
- III (mesures honnêtes) : les taches sont dites « dessin des cases signalées » ; zones et
  mesures viennent toujours du même calcul que la commande. Conforme.
- V (simplicité) : pas de nouvelle bibliothèque graphique ; deux programmes WebGL écrits à la main.

## Fichiers

```
src/defect_detection/pyramid.py      crop()
src/defect_detection/web_server.py   GET /api/scans/{id}/crop.jpg
web/src/viewer/heatLayer.ts          taches et révélateur
web/src/viewer/lampLayer.ts          lampe rasante (nouveau)
web/src/viewer/zoneLayer.ts          cercles au crayon gras
web/src/viewer/Viewer.tsx            canevas relu, point sous le curseur
web/src/panels/*.tsx                 planche d'accueil, planche contact, outils, tracé
web/src/styles/site.css              identité complète
specs/009-refonte-ressuage/contracts/design.md   remplace l'identité décrite en 008
```
