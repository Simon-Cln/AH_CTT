# Détection de défauts sur carlingues Constitution

## Core Principles

### I. Données sources immuables et confidentielles

- `data/raw` MUST rester strictement en lecture seule : aucun fichier n'y est créé, modifié,
  renommé ou supprimé par le code ou par un agent.
- Toute donnée dérivée (tuiles, masques, index, découpages) MUST être écrite dans
  `data/processed` et MUST pouvoir être régénérée entièrement à partir de `data/raw` et du code.
- Les images, archives et poids de modèle MUST NOT entrer dans git ni être envoyés à un service
  externe.

Justification : les scans sont peu nombreux, volumineux et non publics ; une source altérée
ou divulguée ne se rattrape pas.

### II. Découpage par panneau entier (NON NÉGOCIABLE)

- Tout découpage entraînement / validation / test MUST se faire par panneau physique entier,
  jamais par tuile.
- Toutes les représentations d'un même panneau (formats `raw`, `bmp`, `tiff`, `png`, `jpg`,
  variantes gamma, moitiés `A` / `B`, copies de `experimentation`) MUST rester dans le même lot.
- Le découpage MUST être matérialisé dans un fichier versionné, et non recalculé au vol.

Justification : des tuiles voisines d'un même panneau sont quasi identiques ; les répartir
entre entraînement et test gonfle les scores et rend toute conclusion fausse.

### III. Métriques honnêtes et traçables

- Toute métrique annoncée MUST préciser le découpage utilisé, le nombre de panneaux et le nombre
  de défauts du lot de test, par classe.
- Une zone non annotée MUST NOT être tenue pour saine par défaut : les annotations sont
  incomplètes sur certains scans. Une « fausse alarme » en zone non annotée MUST être signalée
  comme non vérifiée, pas comptée d'office comme erreur.
- Les rectangles MUST NOT être traités comme des masques précis ; les métriques au pixel ne
  s'appliquent qu'aux polygones.
- Avec si peu de défauts, tout résultat MUST être accompagné de sa variabilité (validation
  croisée par panneau ou intervalle), et la corrosion MUST être rapportée séparément des autres
  classes.

Justification : sur quelques dizaines de défauts, un chiffre isolé ne prouve rien et un défaut
manqué coûte plus cher qu'une fausse alarme.

### IV. Reproductibilité des expériences

- Chaque expérience MUST enregistrer sa configuration complète, ses graines aléatoires, la
  version du code (commit git) et l'identifiant du découpage utilisé.
- Un résultat qui ne peut pas être relancé à partir de ces éléments MUST NOT être cité ni servir
  de base à une décision.
- Les dépendances MUST être verrouillées (`uv.lock`).

Justification : avec peu de données, les écarts entre méthodes sont du même ordre que le bruit ;
seule la possibilité de relancer permet de les distinguer.

### V. Simplicité et référence d'abord

- Toute nouvelle méthode MUST être comparée à une référence simple déjà mesurée sur le même
  découpage ; sans gain mesuré, la méthode la plus simple est conservée.
- Le pipeline (lecture des scans, découpage en tuiles, conversion des annotations, évaluation)
  MUST être spécifié avant d'être codé. L'exploration de modèles se fait par expériences
  suivies et n'exige pas de spécification préalable.
- Un scan entier MUST NOT être chargé en mémoire sans nécessité démontrée : lecture par fenêtres
  ou par tuiles.

Justification : la contrainte du projet est le manque de défauts annotés, pas le manque de
modèles ; la complexité non justifiée par une mesure masque les vrais problèmes.

## Contraintes techniques

- Langage et outillage : Python 3.12 ou 3.13, environnement géré par `uv`, lint et formatage
  par `ruff`, tests par `pytest`.
- Code dans `src/defect_detection`, tests dans `tests`. Les tests qui lisent les vraies images
  MUST porter le marqueur `slow` ; les tests rapides MUST s'exécuter sans `data/`.
- Annotations d'entrée : JSON X-AnyLabeling placés à côté des images ; leurs coordonnées se
  rapportent à l'image nommée dans `imagePath`, dont l'orientation peut différer d'une variante
  à l'autre.
- Format d'image : une source sans perte MUST être préférée ; le `jpg` n'est utilisé que si
  aucune autre version du scan n'existe.
- Le poste de référence est un Mac Apple Silicon (24 Go de mémoire) : toute étape du pipeline
  MUST pouvoir s'y exécuter, quitte à être plus lente.

## Flux de travail et contrôles qualité

- Fonctionnalités du pipeline : `/speckit-specify` → `/speckit-plan` → `/speckit-tasks` →
  `/speckit-implement`. Chaque plan MUST vérifier explicitement sa conformité aux cinq principes.
- Avant tout commit : `ruff format`, `ruff check` et les tests rapides MUST passer.
- Les hooks Claude du dépôt (protection de `data/raw`, ruff après édition, tests en fin de
  tour) MUST NOT être désactivés ni contournés ; s'ils bloquent à tort, on corrige le hook.
- Tout changement du découpage ou du protocole d'évaluation invalide les résultats antérieurs,
  qui MUST être recalculés ou marqués comme obsolètes.

## Governance

- Cette constitution prévaut sur toute autre pratique du projet. `CLAUDE.md` sert de guide
  d'exécution au quotidien et MUST rester cohérent avec elle.
- Amendement : toute modification est écrite dans ce fichier, avec sa raison, et approuvée par
  le responsable du projet avant d'être commitée.
- Versionnement sémantique : MAJOR pour le retrait ou la redéfinition d'un principe, MINOR pour
  l'ajout d'un principe ou d'une section, PATCH pour une clarification.
- Conformité : chaque spécification, plan et revue vérifie le respect des principes ; tout écart
  MUST être justifié par écrit dans le plan concerné, sinon il est refusé.

**Version**: 1.0.0 | **Ratified**: 2026-12-20 | **Last Amended**: 2026-12-20
