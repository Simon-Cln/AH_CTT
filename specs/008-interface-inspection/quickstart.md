# Quickstart : valider l'interface d'inspection

Prérequis : socle produit, modèle final produit (`specs/006-outil-detection/quickstart.md`),
Node 20 ou plus.

## 1. Installer et construire

```
uv sync --group ml --group web
cd web && npm install && npm run build && cd ..
```

## 2. Tests

```
uv run --group web pytest          # serveur : API, pyramide, zones identiques à la commande
cd web && npm test && cd ..        # site : repères, état, enchaînements
```

## 3. Lancer

```
uv run --group ml --group web defects-web
```

Le navigateur s'ouvre sur `http://127.0.0.1:8765`.

## 4. Parcours à vérifier

1. Choisir un scan jamais analysé : la pièce apparaît et se manipule aussitôt (SC-001).
2. Lancer l'analyse : le trait parcourt la pièce, les réactions s'allument derrière lui, on peut
   zoomer pendant ce temps (SC-002, SC-003).
3. Fin d'analyse : les cadres se tracent, la liste se remplit, sans changement d'écran.
4. Choisir une zone, puis flèches haut et bas : la caméra y va d'un trait (SC-009).
5. Déplacer le réglage : réactions et cadres suivent le curseur (SC-005).
6. Rouvrir le même scan : résultat immédiat, sans calcul (SC-006).
7. Ouvrir `C_3` : l'avertissement « panneau vu à l'apprentissage » est visible.
8. Outils de développement, onglet réseau : aucune requête hors `127.0.0.1` (SC-007).
9. Activer « réduire les animations » dans le système : tout reste utilisable (SC-008).
