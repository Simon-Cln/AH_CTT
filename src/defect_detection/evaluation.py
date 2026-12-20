"""Protocole d'évaluation : un score par tuile en entrée, des mesures par lot en sortie.

Rien n'est écrit ici : `evaluate` renvoie un dictionnaire, ou lève `UsageError` si la
déclaration ou les scores ne sont pas fiables.
"""

import math
import re
from collections import defaultdict

import numpy as np

from .io import UsageError
from .splits import CORROSION_LABELS

CURVE_RATES = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]
DEFAULT_FA_RATES = [0.01, 0.05]
MIN_DEFECTS = 5
ALL = "tous"  # groupe « n'importe quel défaut », pour la séparation globale
_METHOD_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def group_of(label: str) -> str:
    """Groupe de classes : `corrosion` réunit `corrosion` et `pit_corrosion`."""
    return "corrosion" if label in CORROSION_LABELS else label


# --- Vérifications -------------------------------------------------------------------


def validate_declaration(declaration, current_split_id: str) -> None:
    if not isinstance(declaration, dict):
        raise UsageError("déclaration : un objet JSON est attendu")
    for field in ("split_id", "method", "params", "code_version", "seed", "cross_validated"):
        if field not in declaration:
            raise UsageError(f"déclaration : champ « {field} » manquant")
    method = declaration["method"]
    if not isinstance(method, str) or not _METHOD_RE.match(method):
        raise UsageError(
            "déclaration : « method » doit être un nom simple (lettres, chiffres, . _ -)"
        )
    if not isinstance(declaration["params"], dict):
        raise UsageError("déclaration : « params » doit être un objet")
    if not isinstance(declaration["code_version"], str) or not declaration["code_version"].strip():
        raise UsageError("déclaration : « code_version » est vide")
    seed = declaration["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise UsageError("déclaration : « seed » doit être un entier")
    if declaration["cross_validated"] is not True:
        raise UsageError(
            "déclaration : « cross_validated » doit valoir true (chaque tuile notée sans "
            "qu'aucune tuile de son panneau ait servi à régler le détecteur)"
        )
    if declaration["split_id"] != current_split_id:
        raise UsageError(
            f"découpage déclaré « {declaration['split_id']} » différent du découpage en vigueur "
            f"« {current_split_id} »"
        )


def parse_scores(rows: list[dict], tiles: list[dict]) -> dict[str, float]:
    """Scores validés : tuiles connues, sans doublon, valeurs finies, couverture complète."""
    known = {t["tile_id"]: t["status"] for t in tiles}
    scores: dict[str, float] = {}
    for row in rows:
        tile_id = row.get("tile_id")
        if tile_id not in known:
            raise UsageError(f"scores : tuile inconnue « {tile_id} »")
        if tile_id in scores:
            raise UsageError(f"scores : tuile en double « {tile_id} »")
        try:
            value = float(row.get("score"))
        except (TypeError, ValueError):
            raise UsageError(f"scores : score invalide pour la tuile « {tile_id} »") from None
        if not math.isfinite(value):
            raise UsageError(f"scores : score non fini pour la tuile « {tile_id} »")
        scores[tile_id] = value
    missing = sorted(
        t for t, status in known.items() if status in ("defective", "healthy") and t not in scores
    )
    if missing:
        raise UsageError(
            f"scores : {len(missing)} tuiles saines ou avec défaut sans score, "
            f"dont {', '.join(missing[:5])}"
        )
    return scores


# --- Seuil et séparation -------------------------------------------------------------


def threshold_for(healthy: np.ndarray, rate: float) -> tuple[float, int]:
    """(seuil, alarmes sur tuiles saines) pour un taux de fausses alarmes demandé.

    Une tuile est en alarme si son score dépasse strictement le seuil. Avec `N` tuiles saines
    et `n = floor(rate x N)` alarmes autorisées, le seuil est le (n+1)-ième score sain le plus
    élevé : au plus `n` tuiles saines le dépassent, ex æquo compris. Si `n = N`, tout est en
    alarme (seuil `-inf`).
    """
    n_total = len(healthy)
    allowed = min(n_total, math.floor(rate * n_total + 1e-9))
    if allowed >= n_total:
        return -math.inf, n_total
    cut = float(np.sort(healthy)[::-1][allowed])
    return cut, int((healthy > cut).sum())


def auroc(positive: np.ndarray, negative: np.ndarray) -> float | None:
    """Aire sous la courbe ROC par les rangs (ex æquo au rang moyen). None si un côté est vide."""
    if len(positive) == 0 or len(negative) == 0:
        return None
    values = np.concatenate([positive, negative])
    _, inverse, counts = np.unique(values, return_inverse=True, return_counts=True)
    rank = (np.cumsum(counts) - (counts - 1) / 2.0)[inverse]
    u = rank[: len(positive)].sum() - len(positive) * (len(positive) + 1) / 2.0
    return float(u / (len(positive) * len(negative)))


# --- Évaluation ----------------------------------------------------------------------


def _r(x):
    return None if x is None or not math.isfinite(x) else round(float(x), 6)


def _mean_std(values: list[float]) -> tuple[float | None, float | None]:
    if not values:
        return None, None
    mean = float(np.mean(values))
    return mean, (float(np.std(values, ddof=1)) if len(values) > 1 else None)


def evaluate(
    tiles: list[dict],
    links: list[dict],
    split: dict,
    score_rows: list[dict],
    declaration: dict,
    fa_rates: list[float] | None = None,
) -> dict:
    """Résultat complet d'une évaluation (voir data-model.md). N'écrit rien."""
    fa_rates = sorted(set(fa_rates or DEFAULT_FA_RATES))
    if any(not 0 < r <= 1 for r in fa_rates):
        raise UsageError("les taux de fausses alarmes doivent être dans ]0, 1]")
    validate_declaration(declaration, split["split_id"])
    scores = parse_scores(score_rows, tiles)
    rates = sorted(set(fa_rates) | set(CURVE_RATES))

    folds_of_panel = split["folds"]
    panel_of_tile = {}
    by_fold: dict[int, dict[str, list[float]]] = {
        k: {"healthy": [], "unverified": []} for k in range(split["n_folds"])
    }
    n_defective = defaultdict(int)
    for t in tiles:
        if t["panel_id"] not in folds_of_panel:
            raise UsageError(f"le panneau {t['panel_id']} est absent du découpage en vigueur")
        panel_of_tile[t["tile_id"]] = t["panel_id"]
        k = folds_of_panel[t["panel_id"]]
        if t["status"] == "defective":
            n_defective[k] += 1
        elif t["status"] in by_fold[k] and t["tile_id"] in scores:
            by_fold[k][t["status"]].append(scores[t["tile_id"]])

    # Défauts : groupe, panneau, meilleur score parmi les tuiles qu'ils touchent.
    defects: dict[str, dict] = {}
    tiles_of_group: dict[tuple[int, str], set[str]] = defaultdict(set)
    for link in links:
        tile_id = link["tile_id"]
        panel = panel_of_tile[tile_id]
        k = folds_of_panel[panel]
        group = group_of(link["label"])
        d = defects.setdefault(
            link["defect_id"], {"group": group, "panel": panel, "fold": k, "best": -math.inf}
        )
        d["best"] = max(d["best"], scores[tile_id])
        tiles_of_group[(k, group)].add(tile_id)
        tiles_of_group[(k, ALL)].add(tile_id)

    groups = sorted({d["group"] for d in defects.values()}, key=lambda g: (g != "corrosion", g))
    warnings: list[str] = []

    # Par lot : seuils, alarmes, séparation globale.
    thresholds: dict[tuple[int, float], float] = {}
    folds_out = []
    for k in range(split["n_folds"]):
        healthy = np.asarray(by_fold[k]["healthy"], dtype=float)
        unverified = np.asarray(by_fold[k]["unverified"], dtype=float)
        evaluable = len(healthy) > 0
        if not evaluable:
            warnings.append(f"lot {k} non évaluable : aucune tuile saine")
        points = []
        for rate in rates:
            thr, alarms = threshold_for(healthy, rate) if evaluable else (math.inf, 0)
            thresholds[(k, rate)] = thr
            if evaluable and rate in fa_rates and rate * len(healthy) < 1:
                warnings.append(
                    f"lot {k}, taux {rate:g} : moins d'une fausse alarme autorisée "
                    f"({len(healthy)} tuiles saines) ; le taux atteint est 0"
                )
            points.append(
                {
                    "fa_rate": rate,
                    "threshold": _r(thr),
                    "false_alarms": alarms,
                    "fa_achieved": _r(alarms / len(healthy)) if evaluable else None,
                    "unverified_alarms": int((unverified > thr).sum()),
                }
            )
        folds_out.append(
            {
                "fold": k,
                "panels": sorted(p for p, f in folds_of_panel.items() if f == k),
                "n_healthy": len(healthy),
                "n_defective": n_defective[k],
                "n_unverified_scored": len(unverified),
                "evaluable": evaluable,
                "operating_points": points,
                "auroc": {
                    g: _r(
                        auroc(
                            np.asarray([scores[t] for t in sorted(tiles_of_group[(k, g)])]),
                            healthy,
                        )
                    )
                    for g in [*groups, ALL]
                },
            }
        )
    evaluable_folds = [f["fold"] for f in folds_out if f["evaluable"]]

    def found(defect: dict, rate: float) -> bool:
        return defect["best"] > thresholds[(defect["fold"], rate)]

    classes = []
    for g in groups:
        mine = [d for d in defects.values() if d["group"] == g and d["fold"] in evaluable_folds]
        panels = sorted({d["panel"] for d in mine})
        by_rate, by_fold_out = [], []
        for rate in rates:
            per_fold = []
            for k in evaluable_folds:
                ds = [d for d in mine if d["fold"] == k]
                n_found = sum(found(d, rate) for d in ds)
                by_fold_out.append(
                    {
                        "fold": k,
                        "fa_rate": rate,
                        "n_defects": len(ds),
                        "found": n_found,
                        "recall": _r(n_found / len(ds)) if ds else None,
                    }
                )
                if ds:
                    per_fold.append(n_found / len(ds))
            total_found = sum(found(d, rate) for d in mine)
            mean, std = _mean_std(per_fold)
            by_rate.append(
                {
                    "fa_rate": rate,
                    "found": total_found,
                    "recall": _r(total_found / len(mine)) if mine else None,
                    "mean": _r(mean),
                    "std": _r(std),
                    "n_folds": len(per_fold),
                }
            )
        by_panel = []
        for rate in fa_rates:
            for p in panels:
                ds = [d for d in mine if d["panel"] == p]
                n_found = sum(found(d, rate) for d in ds)
                by_panel.append(
                    {
                        "panel_id": p,
                        "fold": folds_of_panel[p],
                        "fa_rate": rate,
                        "n_defects": len(ds),
                        "found": n_found,
                        "recall": _r(n_found / len(ds)),
                    }
                )
        low = len(mine) < MIN_DEFECTS or len(panels) < 2
        if low:
            warnings.append(
                f"classe {g} : effectif faible ({len(mine)} défauts sur {len(panels)} panneaux), "
                "chiffre non concluant"
            )
        classes.append(
            {
                "group": g,
                "n_defects": len(mine),
                "n_panels": len(panels),
                "low_count": low,
                "by_rate": by_rate,
                "by_fold": by_fold_out,
                "by_panel": by_panel,
            }
        )

    corrosion = next((c for c in classes if c["group"] == "corrosion"), None)
    if corrosion is None:
        warnings.append("aucun défaut de corrosion à évaluer")
    else:
        empty = sorted({b["fold"] for b in corrosion["by_fold"] if b["n_defects"] == 0})
        warnings += [f"lot {k} sans défaut de corrosion : exclu de la moyenne" for k in empty]
    main = [
        {**r, "n_defects": corrosion["n_defects"], "n_panels": corrosion["n_panels"]}
        for r in (corrosion["by_rate"] if corrosion else [])
        if r["fa_rate"] in fa_rates
    ]

    return {
        "declaration": declaration,
        "protocol": {
            "fa_rates": fa_rates,
            "curve_rates": CURVE_RATES,
            "min_defects": MIN_DEFECTS,
            "conventions": [
                "un défaut est retrouvé si une tuile qui le touche dépasse le seuil",
                "le seuil est déterminé par lot, sur les tuiles saines du lot évalué",
                "les défauts sont comptés par acquisition",
                "les fausses alarmes sont comptées en tuiles",
                "les tuiles non vérifiées sont comptées à part",
                "les tuiles hors pièce sont exclues",
            ],
        },
        "split": {
            "split_id": split["split_id"],
            "n_folds": split["n_folds"],
            "folds": dict(sorted(folds_of_panel.items())),
        },
        "folds": folds_out,
        "classes": classes,
        "main": main,
        "warnings": warnings,
    }
