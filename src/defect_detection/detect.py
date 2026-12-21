"""Détection de défauts sur un scan : carte de réponse, zones signalées, fichiers de résultat.

La logique n'utilise que `numpy` et `pillow`. Le descripteur (qui, lui, a besoin de `torch`) est
passé en paramètre : une fonction qui reçoit un lot de tuiles `uint8 [B, H, W]` et renvoie
leurs descripteurs `[B, N, C]`, les `N` cases étant rangées ligne par ligne.

Les zones signalées sont des zones suspectes à regarder, pas des défauts certifiés.
"""

import math
from collections.abc import Callable
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from . import io
from .catalog import panel_id
from .matching import reduce_mean
from .pixels import ImageError, open_pixels
from .tiling import grid

BG_LEVEL = 16  # niveau de gris sous lequel un pixel est considéré comme du fond
MIN_PART = 0.5  # part de pixels au-dessus du fond pour qu'une case soit « sur la pièce »
MERGE_DISTANCE = 128  # écart maximal, en pixels, entre deux cases d'une même zone
MIN_CELLS = 2  # nombre de cases en dessous duquel une zone n'est pas listée
ZONE_HEADER = ["rank", "x0", "y0", "x1", "y1", "area_px", "n_cells", "score", "mean_score"]
READING = [
    "Les zones signalées sont des zones suspectes à regarder, pas des défauts certifiés.",
    "Le réglage est une part de surface : l'outil signale toujours quelque chose, même sur une "
    "pièce sans défaut.",
    "Les zones sont des groupes de cases ; elles n'épousent pas le contour exact des défauts.",
    "Les très petites zones ne sont pas listées : elles restent en rouge sur la carte et sont "
    "décomptées ici. Pour les lister, baisser la taille minimale.",
]


def load_model(model_dir: str | Path) -> dict:
    """Modèle final : poids, biais et informations de production."""
    model_dir = Path(model_dir)
    if not (model_dir / "model.npz").exists() or not (model_dir / "model.json").exists():
        raise io.UsageError(
            f"modèle absent dans {model_dir} : le produire avec « uv run --group ml python "
            "experiments/probe_dino.py --target all --weighting defects --final defauts »"
        )
    arrays = np.load(model_dir / "model.npz")
    return {
        "w": arrays["w"].astype(np.float32),
        "b": float(arrays["b"].reshape(-1)[0]),
        "info": io.read_json(model_dir / "model.json"),
    }


def response_map(
    pixels: np.ndarray,
    describe: Callable[[np.ndarray], np.ndarray],
    w: np.ndarray,
    b: float,
    tile_size: int,
    overlap: int,
    batch_size: int = 32,
    on_batch: Callable[[dict], None] | None = None,
) -> tuple[np.ndarray, int]:
    """(carte de réponse, côté d'une case en pixels).

    La carte a une valeur par case du scan ; `-inf` hors pièce. Là où deux tuiles se
    recouvrent, la case garde la réponse la plus forte.

    `on_batch`, s'il est donné, est appelé après chaque lot de tuiles avec : `cell` (côté d'une
    case), `cells` (cases par côté de tuile), `rows`, `cols` (dimensions de la carte),
    `tiles` (liste de `(ligne, colonne, valeurs)` en cases), `done` et `total` (tuiles
    parcourues, tuiles du scan).
    """
    height, width = pixels.shape
    try:
        xs, ys = grid(width, tile_size, overlap), grid(height, tile_size, overlap)
    except ValueError as e:
        raise io.UsageError(f"scan trop petit pour être découpé : {e}") from e

    heat: np.ndarray | None = None
    cell = 0
    cells = 0
    visited = 0
    total = len(xs) * len(ys)

    def flush(positions: list, tiles: list) -> None:
        nonlocal heat, cell, cells
        if not tiles:
            return
        stack = np.stack(tiles)
        logits = np.asarray(describe(stack), dtype=np.float32) @ w + b
        if heat is None:
            cells = math.isqrt(logits.shape[1])
            cell = tile_size // cells
            heat = np.full(
                (math.ceil(height / cell) + 1, math.ceil(width / cell) + 1), -np.inf, np.float32
            )
        on_part = (stack > BG_LEVEL).reshape(len(tiles), cells, cell, cells, cell).mean(
            axis=(2, 4)
        ) >= MIN_PART
        values = np.where(on_part, logits.reshape(len(tiles), cells, cells), -np.inf)
        placed = []
        for (x, y), v in zip(positions, values, strict=True):
            i, j = round(y / cell), round(x / cell)
            view = heat[i : i + cells, j : j + cells]
            np.maximum(view, v[: view.shape[0], : view.shape[1]], out=view)
            placed.append((i, j, v))
        if on_batch is not None:
            on_batch(
                {
                    "cell": cell,
                    "cells": cells,
                    "rows": math.ceil(height / cell),
                    "cols": math.ceil(width / cell),
                    "tiles": placed,
                    "done": visited,
                    "total": total,
                }
            )

    positions, tiles = [], []
    for y in ys:
        band = np.asarray(pixels[y : y + tile_size])  # une bande à la fois en mémoire
        for x in xs:
            visited += 1
            tile = band[:, x : x + tile_size]
            if not (tile > BG_LEVEL).any():
                continue  # tuile entièrement hors pièce : inutile de la décrire
            positions.append((x, y))
            tiles.append(tile)
            if len(tiles) == batch_size:
                flush(positions, tiles)
                positions, tiles = [], []
    flush(positions, tiles)
    if heat is None:  # rien sur la pièce : carte vide, à la résolution par défaut
        cell = max(1, tile_size // 32)
        heat = np.full((math.ceil(height / cell) + 1, math.ceil(width / cell) + 1), -np.inf)
    rows, cols = math.ceil(height / cell), math.ceil(width / cell)
    return heat[:rows, :cols], cell


def threshold_for_share(heat: np.ndarray, share: float) -> tuple[float | None, int]:
    """(seuil, cases signalées) pour signaler au plus `share` des cases situées sur la pièce.

    Une case est signalée si sa réponse dépasse strictement le seuil. `None` si rien n'est
    signalé.
    """
    values = heat[np.isfinite(heat)]
    allowed = min(len(values), math.floor(share * len(values) + 1e-9))
    if allowed <= 0:
        return None, 0
    if allowed >= len(values):
        return -math.inf, len(values)
    cut = float(np.sort(values)[::-1][allowed])
    return cut, int((values > cut).sum())


def find_zones(
    heat: np.ndarray,
    cut: float | None,
    cell: int,
    width: int,
    height: int,
    merge_distance: int = 0,
    min_cells: int = 1,
) -> tuple[list[dict], dict]:
    """(zones listées classées par score, décompte de ce qui est écarté).

    Deux cases signalées sont dans la même zone si leur écart ne dépasse pas
    `merge_distance` pixels ; à distance nulle, il faut qu'elles se touchent par un côté. Les
    zones de moins de `min_cells` cases ne sont pas listées, mais elles sont décomptées.
    """
    dropped = {"n_zones_dropped": 0, "dropped_cells": 0}
    if cut is None:
        return [], dropped
    mask = np.isfinite(heat) & (heat > cut)
    if not mask.any():
        return [], dropped
    reach = merge_distance // cell
    if reach <= 0:  # voisinage par un côté
        labels, _ = ndimage.label(mask)
    else:
        # Deux cases sont liées si leur écart ne dépasse pas `reach` en ligne et en colonne.
        # Élargies par une fenêtre de côté `reach`, elles se recouvrent ou se touchent (coin
        # compris) exactement dans ce cas : on étiquette le masque élargi.
        wide = ndimage.maximum_filter(mask, size=reach, mode="constant", cval=False)
        labels, _ = ndimage.label(wide, structure=np.ones((3, 3), dtype=bool))
    rows, cols = np.nonzero(mask)
    values = heat[rows, cols].astype(np.float64)
    _, zone = np.unique(labels[rows, cols], return_inverse=True)
    n = int(zone.max()) + 1
    count = np.bincount(zone, minlength=n)
    top = np.full(n, -np.inf)
    np.maximum.at(top, zone, values)
    mean = np.bincount(zone, weights=values, minlength=n) / count
    r0, r1 = np.full(n, rows.max() + 1), np.full(n, -1)
    c0, c1 = np.full(n, cols.max() + 1), np.full(n, -1)
    np.minimum.at(r0, zone, rows)
    np.maximum.at(r1, zone, rows)
    np.minimum.at(c0, zone, cols)
    np.maximum.at(c1, zone, cols)

    zones = []
    for k in range(n):
        if count[k] < min_cells:
            dropped["n_zones_dropped"] += 1
            dropped["dropped_cells"] += int(count[k])
            continue
        zones.append(
            {
                "x0": int(c0[k]) * cell,
                "y0": int(r0[k]) * cell,
                "x1": min((int(c1[k]) + 1) * cell, width),
                "y1": min((int(r1[k]) + 1) * cell, height),
                "area_px": int(count[k]) * cell * cell,
                "n_cells": int(count[k]),
                "score": round(float(top[k]), 6),
                "mean_score": round(float(mean[k]), 6),
            }
        )
    zones.sort(key=lambda z: (-z["score"], z["y0"], z["x0"]))
    for rank, z in enumerate(zones, start=1):
        z["rank"] = rank
    return zones, dropped


def render_map(
    pixels: np.ndarray, heat: np.ndarray, cut: float | None, zones: list[dict], cell: int
) -> Image.Image:
    """Scan réduit, réponse en rouge, zones encadrées et numérotées par leur rang."""
    factor = max(1, min(pixels.shape) // 1024)
    thumb = reduce_mean(pixels, factor)
    lo, hi = np.percentile(thumb, [0.5, 99.5])
    base = np.clip((thumb - lo) / max(hi - lo, 1.0) * 255, 0, 255)
    strength = np.zeros(heat.shape, dtype=np.float32)
    if cut is not None:
        flagged = np.isfinite(heat) & (heat > cut)
        if flagged.any():
            top = float(heat[flagged].max())
            floor = cut if math.isfinite(cut) else float(heat[flagged].min())
            strength[flagged] = 0.45 + 0.55 * (heat[flagged] - floor) / max(top - floor, 1e-6)
    layer = Image.fromarray((strength * 255).astype(np.uint8)).resize(
        (thumb.shape[1], thumb.shape[0]), Image.NEAREST
    )
    layer = np.asarray(layer, dtype=np.float32) / 255
    rgb = np.stack(
        [base + (255 - base) * layer, base * (1 - 0.8 * layer), base * (1 - 0.8 * layer)], axis=-1
    )
    im = Image.fromarray(rgb.astype(np.uint8))
    draw = ImageDraw.Draw(im)
    for z in zones[:40]:  # au-delà, les numéros deviennent illisibles
        box = [
            z["x0"] / factor - 3,
            z["y0"] / factor - 3,
            z["x1"] / factor + 3,
            z["y1"] / factor + 3,
        ]
        draw.rectangle(box, outline=(255, 255, 255), width=1)
        draw.text((box[0] + 2, max(box[1] - 11, 0)), str(z["rank"]), fill=(255, 255, 0))
    return im


def detect_scan(
    path: str | Path,
    model: dict,
    describe: Callable[[np.ndarray], np.ndarray],
    share: float,
    out_dir: str | Path,
    batch_size: int = 32,
    merge_distance: int = MERGE_DISTANCE,
    min_cells: int = MIN_CELLS,
) -> dict:
    """Détecte les zones suspectes d'un scan et écrit `carte.jpg`, `zones.csv`, `resume.json`."""
    path, out_dir = Path(path), Path(out_dir)
    if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 < share <= 1:
        raise io.UsageError("la part de surface à signaler doit être dans ]0, 1]")
    if (
        isinstance(merge_distance, bool)
        or not isinstance(merge_distance, int)
        or merge_distance < 0
    ):
        raise io.UsageError("la distance de regroupement doit être un entier positif ou nul")
    if isinstance(min_cells, bool) or not isinstance(min_cells, int) or min_cells < 1:
        raise io.UsageError("la taille minimale d'une zone doit être un entier d'au moins 1 case")
    if not path.is_file():
        raise io.UsageError(f"scan introuvable : {path}")
    try:
        pixels = open_pixels(path)
    except ImageError as e:
        raise io.UsageError(f"scan inutilisable ({e.reason}) : {e}") from e

    info = model["info"]
    heat, cell = response_map(
        pixels, describe, model["w"], model["b"], info["tile_size"], info["overlap"], batch_size
    )
    height, width = pixels.shape
    part_cells = int(np.isfinite(heat).sum())
    cut, flagged = threshold_for_share(heat, share)
    zones, dropped = find_zones(heat, cut, cell, width, height, merge_distance, min_cells)

    warnings = []
    panel = panel_id(path.name)
    if panel is not None and panel in info["training"]["panels"]:
        warnings.append(
            f"le panneau {panel} a servi à l'apprentissage du modèle : le résultat y est optimiste"
        )
    if part_cells == 0:
        warnings.append("aucune pièce visible dans ce scan : rien à signaler")
    reading = list(READING)
    cv = info.get("cross_validation")
    if cv:
        reading.append(
            f"Performance mesurée en validation croisée par panneau ({cv['method']}), pour 5 % de "
            f"tuiles sans annotation signalées : {cv['per_tile']} défauts connus retrouvés par "
            f"tuile, {cv['localized']} au bon endroit. Le modèle final, appris sur tous les "
            "panneaux, n'a pas de mesure propre."
        )
    summary = {
        "scan": path.name,
        "width": width,
        "height": height,
        "model": info,
        "share_requested": share,
        "share_flagged": round(flagged / part_cells, 6) if part_cells else 0.0,
        "threshold": None if cut is None or not math.isfinite(cut) else round(cut, 6),
        "part_cells": part_cells,
        "flagged_cells": flagged,
        "cell_px": cell,
        "n_zones": len(zones),
        "merge_distance_px": merge_distance,
        "min_cells": min_cells,
        **dropped,
        "warnings": warnings,
        "reading": reading,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    io.write_csv(out_dir / "zones.csv", ZONE_HEADER, [[z[k] for k in ZONE_HEADER] for z in zones])
    io.write_json(out_dir / "resume.json", summary)
    render_map(pixels, heat, cut, zones, cell).save(out_dir / "carte.jpg", quality=88)
    return summary
