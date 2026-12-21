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
MIN_HEALTHY = 100  # tuiles saines minimales pour qu'un scan soit mesurable
TOLERANCE = 32.0  # élargissement des boîtes de défaut pour la mesure localisée, en pixels
ALL = "tous"  # groupe « n'importe quel défaut » : mesure principale par défaut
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
    min_healthy: int = MIN_HEALTHY,
    reactions: list[dict] | None = None,
    boxes: dict[str, list[float]] | None = None,
    tolerance: float = TOLERANCE,
    main_group: str = ALL,
) -> dict:
    """Résultat complet d'une évaluation (voir data-model.md de 002, 003 et 004). N'écrit rien.

    Le seuil est déterminé par scan : chaque défaut est comparé aux tuiles saines du scan
    où il est annoté. Les défauts des scans non mesurables sont écartés et décomptés.

    Avec `reactions` (réactions localisées) et `boxes` (boîte de chaque défaut dans le repère du
    scan), le résultat contient aussi la mesure localisée : un défaut n'est retrouvé que si une
    réaction au-dessus du seuil tombe sur lui, à `tolerance` pixels près.

    `main_group` désigne le groupe de la mesure principale : `tous` (tous les défauts, sans
    distinction de type) par défaut, ou un groupe de classes comme `corrosion`.
    """
    fa_rates = sorted(set(fa_rates or DEFAULT_FA_RATES))
    if any(not 0 < r <= 1 for r in fa_rates):
        raise UsageError("les taux doivent être dans ]0, 1]")
    if isinstance(min_healthy, bool) or not isinstance(min_healthy, int) or min_healthy < 1:
        raise UsageError("le minimum de tuiles saines doit être un entier supérieur ou égal à 1")
    validate_declaration(declaration, split["split_id"])
    scores = parse_scores(score_rows, tiles)
    rates = sorted(set(fa_rates) | set(CURVE_RATES))
    folds_of_panel = split["folds"]
    n_folds = split["n_folds"]

    # Tuiles ayant un score, rangées par scan.
    scan_of_tile: dict[str, str] = {}
    panel_of_scan: dict[str, str] = {}
    healthy_of: dict[str, list[float]] = defaultdict(list)
    healthy_ids: dict[str, list[str]] = defaultdict(list)
    n_defective: dict[str, int] = defaultdict(int)
    n_unverified = [0] * n_folds
    for t in tiles:
        if t["panel_id"] not in folds_of_panel:
            raise UsageError(f"le panneau {t['panel_id']} est absent du découpage en vigueur")
        if t["tile_id"] not in scores:
            continue
        scan = t["acquisition_id"]
        scan_of_tile[t["tile_id"]] = scan
        panel_of_scan[scan] = t["panel_id"]
        if t["status"] == "healthy":
            healthy_of[scan].append(scores[t["tile_id"]])
            healthy_ids[scan].append(t["tile_id"])
        elif t["status"] == "defective":
            n_defective[scan] += 1
        elif t["status"] == "unverified":
            n_unverified[folds_of_panel[t["panel_id"]]] += 1

    # Défauts : groupe, scan, meilleur score parmi les tuiles qu'ils touchent.
    defects: dict[str, dict] = {}
    tiles_of_group: dict[tuple[str, str], set[str]] = defaultdict(set)
    for link in links:
        tile_id = link["tile_id"]
        scan = scan_of_tile[tile_id]
        group = group_of(link["label"])
        d = defects.setdefault(
            link["defect_id"],
            {"id": link["defect_id"], "group": group, "scan": scan, "best": -math.inf},
        )
        d["best"] = max(d["best"], scores[tile_id])
        tiles_of_group[(scan, group)].add(tile_id)
        tiles_of_group[(scan, ALL)].add(tile_id)
    for d in defects.values():
        d["panel"] = panel_of_scan[d["scan"]]
        d["fold"] = folds_of_panel[d["panel"]]

    all_groups = sorted({d["group"] for d in defects.values()}, key=lambda g: (g != "corrosion", g))
    report_groups = [ALL, *all_groups]  # « tous » d'abord, puis le détail par type
    if main_group not in report_groups:
        raise UsageError(
            f"groupe principal « {main_group} » absent des données ; "
            f"groupes possibles : {', '.join(report_groups)}"
        )

    def in_group(d: dict, g: str) -> bool:
        return g == ALL or d["group"] == g

    warnings: list[str] = []

    # Par scan : mesurable ou non, seuils, fausses alarmes, séparation globale.
    cuts: dict[tuple[str, float], float] = {}
    alarms: dict[tuple[str, float], int] = {}
    scans_out = []
    measurable: set[str] = set()
    for scan in sorted(panel_of_scan):
        healthy = np.asarray(healthy_of[scan], dtype=float)
        ok = len(healthy) >= min_healthy
        points, auc = [], dict.fromkeys([*all_groups, ALL])
        if ok:
            measurable.add(scan)
            for rate in rates:
                cut, n_alarm = threshold_for(healthy, rate)
                cuts[(scan, rate)], alarms[(scan, rate)] = cut, n_alarm
                points.append(
                    {
                        "fa_rate": rate,
                        "threshold": _r(cut),
                        "false_alarms": n_alarm,
                        "fa_achieved": _r(n_alarm / len(healthy)),
                    }
                )
            for g in auc:
                positive = np.asarray([scores[t] for t in sorted(tiles_of_group[(scan, g)])])
                auc[g] = _r(auroc(positive, healthy))
        scans_out.append(
            {
                "acquisition_id": scan,
                "panel_id": panel_of_scan[scan],
                "fold": folds_of_panel[panel_of_scan[scan]],
                "n_healthy": len(healthy),
                "n_defective": n_defective[scan],
                "measurable": ok,
                "n_defects": {
                    g: sum(d["scan"] == scan and in_group(d, g) for d in defects.values())
                    for g in report_groups
                },
                "found": {
                    g: [
                        sum(
                            d["scan"] == scan and in_group(d, g) and d["best"] > cuts[(scan, r)]
                            for d in defects.values()
                        )
                        for r in fa_rates
                    ]
                    for g in report_groups
                }
                if ok
                else {},
                "operating_points": points,
                "auroc": auc,
            }
        )

    # Défauts écartés : ceux des scans non mesurables.
    kept = [d for d in defects.values() if d["scan"] in measurable]
    dropped = [d for d in defects.values() if d["scan"] not in measurable]
    excluded_scans = []
    for scan in sorted({d["scan"] for d in dropped}):
        n = sum(d["scan"] == scan for d in dropped)
        excluded_scans.append(
            {"acquisition_id": scan, "n_healthy": len(healthy_of[scan]), "n_defects": n}
        )
        warnings.append(
            f"scan {scan} non mesurable ({len(healthy_of[scan])} tuiles sans annotation, minimum "
            f"{min_healthy}) : {n} défauts écartés"
        )
    excluded = {
        "n_defects": {g: sum(in_group(d, g) for d in dropped) for g in report_groups},
        "scans": excluded_scans,
    }

    # Par lot : somme sur ses scans mesurables.
    folds_out = []
    for k in range(n_folds):
        mine = sorted(s for s in measurable if folds_of_panel[panel_of_scan[s]] == k)
        n_healthy = sum(len(healthy_of[s]) for s in mine)
        if not mine:
            warnings.append(f"lot {k} non évaluable : aucun scan mesurable")
        points = []
        for rate in rates:
            n_alarm = sum(alarms[(s, rate)] for s in mine)
            if mine and rate in fa_rates and any(rate * len(healthy_of[s]) < 1 for s in mine):
                warnings.append(
                    f"lot {k}, taux {rate:g} : moins d'une tuile signalée autorisée dans au moins "
                    "un scan ; la part atteinte est inférieure à la part demandée"
                )
            points.append(
                {
                    "fa_rate": rate,
                    "false_alarms": n_alarm,
                    "fa_achieved": _r(n_alarm / n_healthy) if mine else None,
                }
            )
        by_scan = {s["acquisition_id"]: s["auroc"] for s in scans_out}
        fold_auc = {}
        for g in [*all_groups, ALL]:
            values = [by_scan[s][g] for s in mine if by_scan[s][g] is not None]
            fold_auc[g] = _r(float(np.mean(values))) if values else None
        folds_out.append(
            {
                "fold": k,
                "panels": sorted(p for p, f in folds_of_panel.items() if f == k),
                "scans": mine,
                "n_healthy": n_healthy,
                "n_defective": sum(n_defective[s] for s in mine),
                "n_unverified_scored": n_unverified[k],
                "evaluable": bool(mine),
                "operating_points": points,
                "auroc": fold_auc,
            }
        )
    evaluable_folds = [f["fold"] for f in folds_out if f["evaluable"]]

    def build_classes(found, warn: bool) -> list[dict]:
        """Mesures par groupe de classes, pour une règle « défaut retrouvé » donnée."""
        classes = []
        for g in report_groups:
            mine = [d for d in kept if in_group(d, g)]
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
            if low and warn:
                warnings.append(
                    f"classe {g} : effectif faible ({len(mine)} défauts sur "
                    f"{len(panels)} panneaux), chiffre non concluant"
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
        return classes

    def main_of(classes: list[dict]) -> list[dict]:
        chosen = next(c for c in classes if c["group"] == main_group)
        return [
            {
                **r,
                "n_defects": chosen["n_defects"],
                "n_panels": chosen["n_panels"],
                "n_excluded": excluded["n_defects"][main_group],
            }
            for r in chosen["by_rate"]
            if r["fa_rate"] in fa_rates
        ]

    classes = build_classes(lambda d, rate: d["best"] > cuts[(d["scan"], rate)], True)

    chosen = next(c for c in classes if c["group"] == main_group)
    label = "défaut" if main_group == ALL else f"défaut du groupe {main_group}"
    if chosen["n_defects"] == 0:
        warnings.append(f"aucun {label} mesurable")
    else:
        empty = sorted({b["fold"] for b in chosen["by_fold"] if b["n_defects"] == 0})
        warnings += [f"lot {k} sans {label} mesurable : exclu de la moyenne" for k in empty]
    main = main_of(classes)

    # Mesure localisée (004) : un défaut n'est retrouvé que si une réaction tombe sur lui.
    localized = None
    if reactions is not None:
        if boxes is None:
            raise UsageError("mesure localisée : les boîtes des défauts sont requises")
        if (
            isinstance(tolerance, bool)
            or not isinstance(tolerance, (int, float))
            or not math.isfinite(tolerance)
            or tolerance < 0
        ):
            raise UsageError("la tolérance doit être un nombre positif ou nul")
        info = {t["tile_id"]: t for t in tiles}
        tile_best: dict[str, float] = {}
        by_scan: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
        n_ignored = 0
        for row in reactions:
            tile_id = row.get("tile_id")
            t = info.get(tile_id)
            if t is None:
                raise UsageError(f"réactions : tuile inconnue « {tile_id} »")
            try:
                x, y, value = float(row.get("x")), float(row.get("y")), float(row.get("score"))
            except (TypeError, ValueError):
                raise UsageError(
                    f"réactions : valeur invalide pour la tuile « {tile_id} »"
                ) from None
            if not math.isfinite(value):
                raise UsageError(f"réactions : score non fini pour la tuile « {tile_id} »")
            size = float(t["size"])
            if not (0 <= x <= size and 0 <= y <= size):
                raise UsageError(f"réactions : position hors de la tuile « {tile_id} »")
            scan = t["acquisition_id"]
            if scan not in measurable or t["status"] not in ("healthy", "defective"):
                n_ignored += 1
                continue
            tile_best[tile_id] = max(tile_best.get(tile_id, -math.inf), value)
            by_scan[scan].append((float(t["x"]) + x, float(t["y"]) + y, value))

        loc_cuts: dict[tuple[str, float], float] = {}
        loc_points: dict[str, list] = {}
        for scan in sorted(measurable):
            h = np.asarray([tile_best.get(t, -math.inf) for t in healthy_ids[scan]], dtype=float)
            loc_points[scan] = []
            for rate in rates:
                cut, _ = threshold_for(h, rate)
                n_alarm = int((h > cut).sum())  # une tuile sans réaction n'est jamais en alarme
                loc_cuts[(scan, rate)] = cut
                loc_points[scan].append(
                    {
                        "fa_rate": rate,
                        "threshold": _r(cut),
                        "false_alarms": n_alarm,
                        "fa_achieved": _r(n_alarm / len(h)),
                    }
                )
        arrays = {k: np.asarray(v, dtype=float) for k, v in by_scan.items()}
        for d in kept:
            if d["id"] not in boxes:
                raise UsageError(f"mesure localisée : boîte absente pour le défaut « {d['id']} »")
            x0, y0, x1, y1 = (float(v) for v in boxes[d["id"]])
            pts = arrays.get(d["scan"])
            d["best_loc"] = -math.inf
            if pts is not None:
                inside = (
                    (pts[:, 0] >= x0 - tolerance)
                    & (pts[:, 0] <= x1 + tolerance)
                    & (pts[:, 1] >= y0 - tolerance)
                    & (pts[:, 1] <= y1 + tolerance)
                )
                if inside.any():
                    d["best_loc"] = float(pts[inside, 2].max())
        loc_classes = build_classes(
            lambda d, rate: d["best_loc"] > loc_cuts[(d["scan"], rate)], False
        )
        localized = {
            "tolerance": float(tolerance),
            "n_points": sum(len(v) for v in by_scan.values()),
            "n_ignored": n_ignored,
            "scans": [
                {
                    "acquisition_id": scan,
                    "operating_points": loc_points[scan],
                    "found": {
                        g: [
                            sum(
                                d["scan"] == scan
                                and in_group(d, g)
                                and d["best_loc"] > loc_cuts[(scan, r)]
                                for d in kept
                            )
                            for r in fa_rates
                        ]
                        for g in report_groups
                    },
                }
                for scan in sorted(measurable)
            ],
            "classes": loc_classes,
            "main": main_of(loc_classes),
        }

    return {
        "declaration": declaration,
        "protocol": {
            "fa_rates": fa_rates,
            "curve_rates": CURVE_RATES,
            "min_defects": MIN_DEFECTS,
            "min_healthy": min_healthy,
            "main_group": main_group,
            **({"tolerance": float(tolerance)} if reactions is not None else {}),
            "conventions": [
                "un défaut est retrouvé si une tuile qui le touche dépasse le seuil de son scan",
                "le seuil est déterminé par scan, sur les tuiles sans annotation du scan évalué",
                "les défauts des scans sans assez de tuiles sans annotation sont écartés",
                "les défauts sont comptés par acquisition",
                "une tuile sans annotation signalée n'est pas forcément une erreur",
                "les tuiles non vérifiées et hors pièce ne sont pas mesurées",
            ],
        },
        "split": {
            "split_id": split["split_id"],
            "n_folds": n_folds,
            "folds": dict(sorted(folds_of_panel.items())),
        },
        "scans": scans_out,
        "excluded": excluded,
        "folds": folds_out,
        "classes": classes,
        "main": main,
        "localized": localized,
        "warnings": warnings,
    }
