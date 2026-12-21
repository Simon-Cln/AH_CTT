"""Expérience : classifieur linéaire sur les descripteurs DINOv2, appris sur les défauts annotés.

Chaque tuile est décrite par une grille de descripteurs (voir `extract_features.py`). Pour
noter les tuiles d'un lot, on apprend, sur les AUTRES lots uniquement, une régression
logistique qui distingue les descripteurs situés sur un défaut de corrosion annoté de ceux de
tuiles saines. Le score d'une tuile est la moyenne de ses réponses les plus fortes.

Tous les réglages sont fixés avant de voir les résultats ; aucun n'est choisi sur le lot testé.

Lancer :
    uv run --group ml python experiments/probe_dino.py
"""

import argparse
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageDraw

from defect_detection import io
from defect_detection.baselines import code_version, make_declaration
from defect_detection.evaluation import group_of
from defect_detection.splits import current_split


def positive_cells(links: list[dict], grid: int, tile_size: int) -> np.ndarray:
    """Cases de la grille recouvertes, pour un quart au moins, par une boîte de défaut."""
    cell = tile_size / grid
    mask = np.zeros((grid, grid), dtype=bool)
    for link in links:
        x0, y0, x1, y1 = (float(link[k]) for k in ("x0", "y0", "x1", "y1"))
        need = 0.25 * min(cell * cell, max((x1 - x0) * (y1 - y0), 1.0))
        for i in range(max(0, int(y0 // cell)), min(grid, math.ceil(y1 / cell))):
            for j in range(max(0, int(x0 // cell)), min(grid, math.ceil(x1 / cell))):
                w = min(x1, (j + 1) * cell) - max(x0, j * cell)
                h = min(y1, (i + 1) * cell) - max(y0, i * cell)
                if w > 0 and h > 0 and w * h >= need:
                    mask[i, j] = True
    return mask.reshape(-1)


def polygon_cells(polygons: list[list], grid: int, tile_size: int) -> np.ndarray:
    """Cases de la grille situées sur un contour précis (points dans le repère de la tuile).

    Une case est retenue si le contour en couvre au moins un quart, ou si elle contient au
    moins un quart de la surface du contour (cas des défauts plus petits qu'une case).
    """
    scale = 4
    n = tile_size // scale
    c = n // grid
    mask = np.zeros(grid * grid, dtype=bool)
    for points in polygons:
        im = Image.new("L", (n, n), 0)
        ImageDraw.Draw(im).polygon([(x / scale, y / scale) for x, y in points], fill=1)
        m = np.asarray(im, dtype=np.float32)[: grid * c, : grid * c]
        if m.sum() == 0:
            continue
        cover = m.reshape(grid, c, grid, c).mean(axis=(1, 3))
        mask |= ((cover >= 0.25) | (cover * c * c >= 0.25 * m.sum())).reshape(-1)
    return mask


def fit_logistic(
    x: torch.Tensor,
    y: torch.Tensor,
    weight_decay: float,
    steps: int,
    sample_weight: torch.Tensor | None = None,
):
    """Régression logistique équilibrée entre classes ; renvoie (poids, biais).

    Les deux classes pèsent autant. `sample_weight` répartit le poids de la classe positive
    entre ses exemples (par défaut, à parts égales).
    """
    w = torch.zeros(x.shape[1], requires_grad=True)
    b = torch.zeros(1, requires_grad=True)
    pos, neg = y == 1, y == 0
    share = neg.sum() / len(y)  # poids total de chaque classe, comme avec pos_weight
    sw = torch.ones(len(y)) if sample_weight is None else sample_weight.clone().float()
    weights = torch.where(pos, share * sw / sw[pos].sum().clamp(min=1e-12), 1.0 / len(y))
    opt = torch.optim.LBFGS([w, b], max_iter=steps, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        bce = torch.nn.functional.binary_cross_entropy_with_logits(x @ w + b, y, reduction="none")
        loss = (weights * bce).sum() + weight_decay * (w * w).sum()
        loss.backward()
        return loss

    opt.step(closure)
    return w.detach(), b.detach()


def write_final_model(a, out, index, split, tiles, links, fold, healthy, x_all, y_all, w_all):
    """Apprend sur tous les lots et écrit `model.npz` et `model.json` pour `defects-detect`."""
    mean, std = x_all.mean(0), x_all.std(0).clamp(min=1e-6)
    w, b = fit_logistic((x_all - mean) / std, y_all, a.weight_decay, a.steps, w_all)
    w_raw, b_raw = w / std, b - (mean / std) @ w  # s'applique aux descripteurs bruts
    target = out / "models" / a.final
    target.mkdir(parents=True, exist_ok=True)
    np.savez(target / "model.npz", w=w_raw.numpy(), b=b_raw.numpy())

    ids = index["tile_ids"]
    used = [t for n, t in enumerate(ids) if healthy[n] or t in links]
    cross_validation = None
    measured = out / "evaluations" / f"probe-dinov2-s14-tous-{split['split_id']}" / "results.json"
    if a.target == "all" and a.weighting == "defects" and not a.clean_rounds and measured.exists():
        result = io.read_json(measured)
        per_tile = next(m for m in result["main"] if m["fa_rate"] == 0.05)
        local = next(m for m in result["localized"]["main"] if m["fa_rate"] == 0.05)
        cross_validation = {
            "method": result["declaration"]["method"],
            "per_tile": f"{per_tile['found']} / {per_tile['n_defects']}",
            "localized": f"{local['found']} / {local['n_defects']}",
        }
    tile_meta = io.read_json(out / "tiles.meta.json")
    io.write_json(
        target / "model.json",
        {
            "name": a.final,
            "descriptor": {
                "model": index["model"],
                "input_size": index["input_size"],
                "crops": index.get("crops", 1),
            },
            "tile_size": tile_meta["tile_size"],
            "overlap": tile_meta["overlap"],
            "training": {
                "target": a.target,
                "positives": a.positives,
                "weighting": a.weighting,
                "neg_per_tile": a.neg_per_tile,
                "weight_decay": a.weight_decay,
                "steps": a.steps,
                "seed": a.seed,
                "n_defects": len({link["defect_id"] for ls in links.values() for link in ls}),
                "n_positive_cells": int(y_all.sum()),
                "n_negative_cells": int((y_all == 0).sum()),
                "panels": sorted({tiles[t]["panel_id"] for t in used}),
                "n_panels": len({tiles[t]["panel_id"] for t in used}),
                "split_id": split["split_id"],
            },
            "code_version": code_version(),
            "cross_validation": cross_validation,
        },
    )
    print(f"modèle final écrit : {target}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--splits-dir", default="splits")
    p.add_argument("--features", default="dinov2-s14-448")
    p.add_argument(
        "--target",
        choices=["corrosion", "all"],
        default="corrosion",
        help="défauts servant d'exemples positifs : la corrosion seule, ou tous les types",
    )
    p.add_argument(
        "--positives",
        choices=["boxes", "polygons"],
        default="boxes",
        help="boxes : toutes les boîtes de corrosion ; polygons : seulement les contours précis",
    )
    p.add_argument(
        "--weighting",
        choices=["cells", "defects"],
        default="cells",
        help="cells : chaque case positive pèse autant ; defects : chaque défaut pèse autant",
    )
    p.add_argument("--neg-per-tile", type=int, default=8)
    p.add_argument(
        "--clean-fraction",
        type=float,
        default=0.1,
        help="part des négatifs les plus suspects retirée à chaque tour de nettoyage",
    )
    p.add_argument("--clean-rounds", type=int, default=0, help="tours de nettoyage des négatifs")
    p.add_argument("--weight-decay", type=float, default=1e-3)
    p.add_argument("--steps", type=int, default=200)
    p.add_argument("--top-fraction", type=float, default=0.01)
    p.add_argument("--points-per-tile", type=int, default=10, help="réactions exportées par tuile")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--name", default="probe-dinov2-s14")
    p.add_argument(
        "--final",
        default=None,
        metavar="NOM",
        help="apprend sur TOUS les lots et écrit le modèle final de l'outil defects-detect "
        "(aucune évaluation : le modèle a vu tous les panneaux)",
    )
    a = p.parse_args()

    out = Path(a.out_dir)
    source = out / "cache" / "features" / a.features
    index = io.read_json(source / "index.json")
    features = np.load(source / "features.f16.npy", mmap_mode="r")
    n_cells = features.shape[1]
    grid = math.isqrt(n_cells)
    split = current_split(a.splits_dir)
    tiles = {t["tile_id"]: t for t in io.read_csv(out / "tiles.csv")}
    links = defaultdict(list)
    for link in io.read_csv(out / "tile_defects.csv"):
        if a.target == "all" or group_of(link["label"]) == "corrosion":
            links[link["tile_id"]].append(link)

    contours = {}
    if a.positives == "polygons":
        annotations = io.read_json(out / "annotations.json")["acquisitions"]
        contours = {
            d["defect_id"]: d["points"]
            for q in annotations.values()
            for d in q["defects"]
            if d["shape_type"] == "polygon"
        }

    def positives_of(tile_id: str) -> np.ndarray:
        t = tiles[tile_id]
        if a.positives == "boxes":
            return positive_cells(links[tile_id], grid, int(t["size"]))
        x0, y0 = int(t["x"]), int(t["y"])
        polygons = [
            [(x - x0, y - y0) for x, y in contours[link["defect_id"]]]
            for link in links[tile_id]
            if link["defect_id"] in contours
        ]
        return polygon_cells(polygons, grid, int(t["size"]))

    fold = np.array([split["folds"][tiles[t]["panel_id"]] for t in index["tile_ids"]])
    healthy = np.array([tiles[t]["status"] == "healthy" for t in index["tile_ids"]])
    rng = np.random.default_rng(a.seed)
    torch.manual_seed(a.seed)

    # Exemples d'apprentissage : cases sur un défaut de corrosion, et cases de tuiles saines.
    xs, ys, fs, ws = [], [], [], []
    for n, tile_id in enumerate(index["tile_ids"]):
        if healthy[n]:
            cells = rng.choice(n_cells, a.neg_per_tile, replace=False)
            label = 0.0
        elif tile_id in links:
            # avec `polygons`, une tuile qui n'a que des rectangles ne donne aucun exemple :
            # ses cases restent « inconnues »
            cells = np.flatnonzero(positives_of(tile_id))
            label = 1.0
            if a.weighting == "defects" and len(cells):
                # chaque défaut de la tuile répartit un poids de 1 entre ses cases
                per_cell = np.zeros(n_cells)
                for link in links[tile_id]:
                    own = np.flatnonzero(positive_cells([link], grid, int(tiles[tile_id]["size"])))
                    if len(own):
                        per_cell[own] = np.maximum(per_cell[own], 1.0 / len(own))
                weight = per_cell[np.sort(cells)]
        else:
            continue  # tuile avec un défaut d'une autre classe : ni positive ni négative
        if len(cells):
            xs.append(np.asarray(features[n, np.sort(cells)], dtype=np.float32))
            ys += [label] * len(cells)
            ws += list(weight) if label == 1.0 and a.weighting == "defects" else [1.0] * len(cells)
            fs += [fold[n]] * len(cells)
    x_all = torch.from_numpy(np.concatenate(xs))
    y_all = torch.tensor(ys)
    w_all = torch.tensor(ws, dtype=torch.float32)
    f_all = torch.tensor(np.array(fs))
    print(
        f"exemples : {int(y_all.sum())} cases de défaut, {int((y_all == 0).sum())} cases sans "
        "annotation",
        flush=True,
    )

    if a.final:
        write_final_model(a, out, index, split, tiles, links, fold, healthy, x_all, y_all, w_all)
        return

    scores = {}
    weights = {}  # classifieur de chaque lot, pour les cartes de réponse
    points = []  # réactions localisées : centre et réponse des cases les plus fortes
    k_top = max(1, round(a.top_fraction * n_cells))
    for k in range(split["n_folds"]):
        train = f_all != k
        mean, std = x_all[train].mean(0), x_all[train].std(0).clamp(min=1e-6)
        x_train, y_train, w_train = (x_all[train] - mean) / std, y_all[train], w_all[train]
        w, b = fit_logistic(x_train, y_train, a.weight_decay, a.steps, w_train)
        dropped = 0
        for _ in range(a.clean_rounds):
            # Les cases sans annotation que le classifieur juge les plus suspectes sont
            # probablement des défauts non annotés : on les retire des négatifs et on réapprend.
            negative = y_train == 0
            response = x_train @ w + b
            cut = torch.quantile(response[negative], 1 - a.clean_fraction)
            keep = ~(negative & (response > cut))
            dropped += int((~keep).sum())
            x_train, y_train, w_train = x_train[keep], y_train[keep], w_train[keep]
            w, b = fit_logistic(x_train, y_train, a.weight_decay, a.steps, w_train)
        if dropped:
            print(f"lot {k} : {dropped} cases sans annotation retirées des négatifs", flush=True)
        w_raw = w / std  # le classifieur s'applique ensuite aux descripteurs bruts
        b_raw = b - (mean / std) @ w
        weights[f"w{k}"], weights[f"b{k}"] = w_raw.numpy(), b_raw.numpy()
        test = np.flatnonzero(fold == k)
        for start in range(0, len(test), 256):
            chunk = test[start : start + 256]
            f = torch.from_numpy(np.asarray(features[chunk], dtype=np.float32))
            logits = f @ w_raw + b_raw
            top = logits.topk(k_top, dim=1).values.mean(dim=1)
            strongest = logits.topk(a.points_per_tile, dim=1)
            for row, (n, s) in enumerate(zip(chunk, top.tolist(), strict=True)):
                tile_id = index["tile_ids"][n]
                scores[tile_id] = round(s, 6)
                cell = int(tiles[tile_id]["size"]) / grid
                for value, c in zip(
                    strongest.values[row].tolist(), strongest.indices[row].tolist(), strict=True
                ):
                    i, j = divmod(c, grid)
                    points.append([tile_id, (j + 0.5) * cell, (i + 0.5) * cell, round(value, 6)])
        print(
            f"lot {k} : appris sur {int((y_all[train] == 1).sum())} cases de corrosion et "
            f"{int((y_all[train] == 0).sum())} saines, {len(test)} tuiles notées",
            flush=True,
        )

    target = out / "predictions" / a.name
    io.write_csv(
        target / "scores.csv", ["tile_id", "score"], [list(s) for s in sorted(scores.items())]
    )
    np.savez(target / "weights.npz", **weights)
    io.write_csv(target / "points.csv", ["tile_id", "x", "y", "score"], sorted(points))
    params = {
        "features": a.features,
        "model": index["model"],
        "input_size": index["input_size"],
        "neg_per_tile": a.neg_per_tile,
        "weight_decay": a.weight_decay,
        "steps": a.steps,
        "top_fraction": a.top_fraction,
        "points_per_tile": a.points_per_tile,
        "target": a.target,
        "positives": a.positives,
        "weighting": a.weighting,
        "clean_fraction": a.clean_fraction if a.clean_rounds else 0.0,
        "clean_rounds": a.clean_rounds,
        "training": "cases sur défauts de corrosion annotés et cases de tuiles saines, autres lots",
    }
    io.write_json(
        target / "declaration.json", make_declaration(a.name, params, a.seed, split["split_id"])
    )
    print(
        f"uv run defects-eval run --scores {target / 'scores.csv'} "
        f"--declaration {target / 'declaration.json'} --points {target / 'points.csv'}"
    )


if __name__ == "__main__":
    main()
