# Contrat : API locale et commande

Commande : `uv run --group ml --group web defects-web [--port 8765] [--no-open]`. Le serveur
n'écoute que sur `127.0.0.1`.

| Méthode et chemin | Rôle |
|---|---|
| `GET /api/scans` | Liste des scans, état du modèle. |
| `GET /api/scans/{id}/image` | Dimensions, taille des morceaux, niveau maximal. |
| `GET /api/scans/{id}/tiles/{niveau}/{colonne}_{ligne}.jpg` | Un morceau d'image. |
| `GET /api/scans/{id}/overview.jpg` | La pièce entière, réduite. |
| `GET /api/scans/{id}/annotations` | Formes de l'annotateur dans le repère d'affichage (`id`, `kind`, `points`, `view`), sans le type de défaut. |
| `GET /api/scans/{id}/crop.jpg?x0=&y0=&x1=&y1=&side=` | Extrait d'une boîte du repère d'affichage, d'au plus `side` px de côté (422 si la boîte est vide). |
| `POST /api/scans/{id}/analysis` | Lance l'analyse si elle n'existe pas et ne tourne pas. |
| `GET /api/scans/{id}/analysis/events` | Flux de l'avancement. |
| `GET /api/scans/{id}/heat` | Carte de réponse en binaire (`float32`), dimensions dans les en-têtes. |
| `GET /api/scans/{id}/zones?share=&merge_distance=&min_cells=` | Résultat pour un réglage. |
| `GET /` et fichiers statiques | Le site construit. |

Erreurs : `404` scan inconnu ; `409` analyse absente ; `422` réglage invalide ; `503` modèle
absent, avec la commande pour le produire. Corps `{"detail": "..."}` en français.

Repère : les pièces sont présentées couchées. Dimensions, morceaux d'image, carte de réponse et
événements d'analyse sont dans ce repère d'affichage ; chaque zone garde ses coordonnées dans le
scan et porte en plus `view`, sa boîte dans le repère d'affichage.

Garanties : aucune écriture dans les données brutes ; les zones renvoyées sont celles de
`defect_detection.detect.find_zones` ; une seule analyse à la fois.
