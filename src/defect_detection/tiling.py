"""Index de tuiles : position, statut et défauts touchés. Les pixels ne sont pas recopiés."""

from pathlib import Path

import numpy as np

from .pixels import open_pixels

TILE_HEADER = [
    "tile_id",
    "panel_id",
    "acquisition_id",
    "x",
    "y",
    "size",
    "status",
    "fg_fraction",
    "n_defects",
    "labels",
]
LINK_HEADER = ["tile_id", "defect_id", "label", "shape_type", "x0", "y0", "x1", "y1"]


def grid(length: int, size: int, overlap: int) -> list[int]:
    """Positions des tuiles le long d'un axe : couverture complète, dernière recalée au bord."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("taille de tuile et recouvrement incohérents")
    if length < size:
        raise ValueError(f"image ({length} px) plus petite que la tuile ({size} px)")
    stride = size - overlap
    positions = list(range(0, length - size + 1, stride))
    if positions[-1] != length - size:
        positions.append(length - size)
    return positions


def touches(bbox: list[float], x: int, y: int, size: int) -> bool:
    """La boîte englobante du défaut recouvre-t-elle la tuile ?"""
    x0, y0, x1, y1 = bbox
    return x0 < x + size and x1 > x and y0 < y + size and y1 > y


def tile_status(n_defects: int, fg_fraction: float, min_fg_fraction: float, flags: list) -> str:
    """Règle de statut, dans l'ordre du modèle de données."""
    if n_defects > 0:
        return "defective"
    if fg_fraction < min_fg_fraction:
        return "out_of_part"
    if "non_annotee" in flags or "annotation_incomplete_possible" in flags:
        return "unverified"
    return "healthy"


def build_tiles(
    raw_dir: str | Path,
    catalog: dict,
    annotations: dict,
    tile_size: int = 1024,
    overlap: int = 256,
    bg_level: int = 16,
    min_fg_fraction: float = 0.05,
) -> tuple[list[list], list[list]]:
    """Lignes de `tiles.csv` et de `tile_defects.csv`."""
    raw_dir = Path(raw_dir)
    tiles: list[list] = []
    links: list[list] = []
    for acq in catalog["acquisitions"]:
        if acq["kind"] != "scan":
            continue
        acq_id = acq["acquisition_id"]
        ann = annotations["acquisitions"][acq_id]
        defects = ann["defects"]
        pixels = open_pixels(raw_dir / acq["reference"])
        h, w = pixels.shape
        xs, ys = grid(w, tile_size, overlap), grid(h, tile_size, overlap)
        for y in ys:
            band = np.asarray(pixels[y : y + tile_size])  # une bande à la fois en mémoire
            for x in xs:
                fg = float((band[:, x : x + tile_size] > bg_level).mean())
                tile_id = f"{acq_id}-y{y:05d}-x{x:05d}"
                hit = [d for d in defects if touches(d["bbox"], x, y, tile_size)]
                for d in hit:
                    x0, y0, x1, y1 = d["bbox"]
                    links.append(
                        [
                            tile_id,
                            d["defect_id"],
                            d["label"],
                            d["shape_type"],
                            round(max(x0, x) - x, 2),
                            round(max(y0, y) - y, 2),
                            round(min(x1, x + tile_size) - x, 2),
                            round(min(y1, y + tile_size) - y, 2),
                        ]
                    )
                tiles.append(
                    [
                        tile_id,
                        acq["panel_id"],
                        acq_id,
                        x,
                        y,
                        tile_size,
                        tile_status(len(hit), fg, min_fg_fraction, ann["flags"]),
                        f"{fg:.4f}",
                        len(hit),
                        "|".join(sorted({d["label"] for d in hit})),
                    ]
                )
    return tiles, links
