# Détection de défauts sur carlingues d'hélicoptère

But : détecter automatiquement les défauts (corrosion en priorité, puis rayures, abrasion, chocs)
sur des scans de carlingues. Contrainte principale : très peu de défauts annotés.

## Données

```
data/raw/20251006/         session du 6 oct. 2025 (jpg et png uniquement)
data/raw/20251015/         session du 15 oct. 2025 (raw, bmp, tiff ; incomplète : F_3 n'a que son .bmp)
data/raw/experimentation/  copies tournées de scans des sessions, ré-annotées plus finement
data/processed/            produits du socle de données (régénérables, hors git)
splits/                    découpages en lots, versionnés
```

- `data/raw` est **immuable** (un hook bloque toute écriture). Tout dérivé va dans `data/processed`.
- `data/` n'est pas dans git. Ne jamais y ajouter d'image ni la copier ailleurs.
- Scans : niveaux de gris 8 bits, 16 384 px sur 35 000 à 60 000 px. Lire par fenêtres
  (`defect_detection.pixels.open_pixels` puis `read_window`).
- **Panneau** = pièce physique, déduite du nom (`C_1`, `F_3`, `T1_1`). **Acquisition** = un scan
  distinct d'un panneau. **Un nom de fichier n'identifie pas un scan** : `C_5.raw`, `C_5A.jpg` et
  `C_5B.jpg` sont trois scans différents de la même pièce, et `F_1.raw` n'est pas le même scan que
  `F_1.jpg`. Le rattachement se fait par comparaison de contenu (`matching.py`).
- Les variantes `gamma` sont en RVB et tournées d'un quart de tour, dans un sens variable.
- Annotations : JSON X-AnyLabeling à côté de l'image (`shapes[].label`, `shape_type`, `points`),
  dans le repère de l'image nommée par `imagePath`. Rectangles, polygones et lignes brisées sont
  mélangés ; un rectangle n'est pas un masque précis. Une annotation ne se reporte jamais d'une
  acquisition à une autre.
- Classes : `corrosion`, `pit_corrosion`, `dark_spots`, `scratch`, `abrasion`, `indent`, `unknown`.
- **Les annotations sont très incomplètes** (confirmé le 2026-12-21) : l'annotateur a marqué les
  plus gros défauts visibles, pas tous. Une tuile `healthy` signifie « sans défaut annoté », pas
  « saine ». La part de tuiles signalées n'est donc pas un taux d'erreur, et les exemples négatifs
  d'apprentissage sont bruités. Juger si une zone est un défaut demande l'annotateur ou un
  expert métier.
- Détail des constats : `specs/001-socle-donnees/research.md`.

## Cadre fixé par l'utilisateur (2026-12-21)

- Les zones annotées sont des défauts. Il n'y a pas d'expert : on ne peut pas certifier
  d'autres défauts, et on fait avec les annotations existantes.
- On cherche à trouver les défauts, **sans distinguer leur type**. La mesure principale porte
  sur tous les défauts annotés (groupe `tous`) ; ne pas travailler la classification par type.
- Ne jamais écrire « fausse alarme » ni « tuile saine » dans un rapport : dire « tuile sans
  annotation signalée ». Les champs `fa_rate`, `false_alarms`, `healthy` gardent leur nom dans
  les fichiers. Détail : `specs/005-tous-defauts/`.

## Règles de méthode (non négociables)

1. **Découpage entraînement / test par panneau entier**, jamais par tuile. Toutes les
   acquisitions et toutes les images d'un même panneau restent dans le même lot.
2. Toute métrique annoncée précise le découpage utilisé et le nombre de défauts dans le lot de test.
3. Une zone non annotée n'est pas forcément saine : les annotations sont incomplètes sur certains
   scans (`20251015/F_1.json`, 26 formes, et `experimentation/F_1.json`, 63 formes, annotent le
   même scan). Les tuiles `unverified` ne sont pas des tuiles saines.
4. Graines aléatoires fixées et configuration enregistrée pour chaque expérience.

## Commandes

```
uv sync                 # installe l'environnement
uv run defects-data all # catalogue, annotations, tuiles, découpage, rapport (data/processed)
uv run defects-eval baseline --method random|pixels   # scores d'une référence sans apprentissage
uv run defects-eval run --scores S.csv --declaration D.json   # évalue des scores
uv run --group ml defects-detect scan FICHIER   # zones suspectes d'un scan (carte, liste, résumé)
uv run --group ml --group web defects-web       # site local d'inspection (127.0.0.1:8765)
cd web && npm run build && npm test             # construit et teste le site
uv run pytest           # tests rapides (les tests marqués slow sont exclus)
uv run pytest -m slow   # tests qui lisent les vraies images
uv run ruff check .     # lint
uv run ruff format .    # formatage
```

## Organisation du travail

- Code dans `src/defect_detection`, tests dans `tests`.
- Le pipeline (données, découpage en tuiles, évaluation) se spécifie avant d'être codé.
  L'exploration de modèles se fait par expériences suivies, pas par spécifications.
- Fonctionnalités : Spec Kit (`specs/`, constitution dans `.specify/memory/constitution.md`).
- Le découpage en vigueur est `splits/current.json` ; tout résultat cite son identifiant.
- Évaluer un détecteur : un CSV `tile_id,score` (plus haut = plus suspect) couvrant toutes les
  tuiles `defective` et `healthy`, et une déclaration JSON (`split_id`, `method`, `params`,
  `code_version`, `seed`, `cross_validated: true`). Depuis Python :
  `defect_detection.evaluation.evaluate`. Détail : `specs/002-protocole-evaluation/`.
- Tout résultat se compare à la référence `random` sur le même découpage : un défaut touche
  plusieurs tuiles, donc le hasard retrouve plus de défauts que la part de tuiles signalées.
- Le seuil d'évaluation est déterminé par scan : un défaut n'est comparé qu'aux tuiles sans annotation
  de son propre scan. Un scan qui n'en a pas d'utilisable (aujourd'hui `F_1-03`, 63 défauts) est
  écarté de la mesure et décompté. Détail : `specs/003-seuil-par-scan/`.
- Mesure localisée : avec `--points` (CSV `tile_id,x,y,score`), un défaut n'est retrouvé que si
  une réaction tombe dans sa boîte à 32 px près. À donner avec la mesure par tuile, jamais
  seule. Détail : `specs/004-mesure-localisee/`.
- Outil final : `defects-detect scan` applique le modèle `data/processed/models/defauts`
  (produit par `experiments/probe_dino.py --target all --weighting defects --final defauts`).
  Les cases signalées distantes d'au plus 128 px forment une zone ; les zones de moins de
  2 cases ne sont pas listées mais restent décomptées (`specs/007-zones-lisibles/`).
  Le réglage est une part de surface, pas un seuil absolu ; la performance à citer est celle de
  la validation croisée, jamais celle du modèle final. `describe.py` a besoin du groupe `ml` et
  ne doit être importé qu'à l'usage. Détail : `specs/006-outil-detection/`.
- Site d'inspection : serveur dans `web_server.py`, `web_state.py`, `pyramid.py` (groupe `web`),
  site dans `web/` (React, OpenSeadragon, GSAP). Tout reste sur `127.0.0.1` : ne jamais ajouter
  de ressource chargée depuis un autre hôte (police, script, mesure d'usage). Les pièces sont
  présentées couchées : l'API parle le repère d'affichage, les zones gardent leurs coordonnées
  de scan. Direction « Rotor » : blanc et encre, sobre à l'écran ; une seule couleur vive
  (orange haute visibilité) et seulement sur ce que le détecteur signale, jamais dans
  l'habillage ; polices Archivo (maigre et large pour les titres) et B612 Mono ; pas de texte
  d'explication dans les volets (tout est dans l'aide). Les taches sont un dessin des cases
  signalées ; zones et mesures restent celles de `defects-detect`. Détail : `specs/008…`,
  `specs/009…` et `specs/010-direction-rotor/contracts/design.md` (identité en vigueur).
- Expériences dans `experiments/`, consignées dans `experiments/JOURNAL.md` ; les descripteurs
  DINOv2 sont en cache dans `data/processed/cache/features/`.
- Résultats dans `data/processed/evaluations/`, hors git.
- Hooks Claude (`.claude/settings.json`) : protection de `data/raw`, ruff après chaque édition,
  tests rapides en fin de tour.
