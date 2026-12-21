"""Outils communs aux expériences : lecture des tuiles par lots, descripteurs DINOv2."""

import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from defect_detection.describe import Describer  # noqa: F401  (réexporté pour les expériences)
from defect_detection.pixels import open_pixels


def tiles_by_acquisition(tiles: list[dict]) -> dict[str, dict[int, list[dict]]]:
    out: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for t in tiles:
        out[t["acquisition_id"]][int(t["y"])].append(t)
    return out


def batches(raw_dir: Path, catalog: dict, tiles: list[dict], batch_size: int):
    """Lots de (tuiles, pixels uint8 [B, H, W]), une acquisition à la fois, lue par bandes."""
    reference = {a["acquisition_id"]: a["reference"] for a in catalog["acquisitions"]}
    grouped = tiles_by_acquisition(tiles)
    for acq_id in sorted(grouped):
        pixels = open_pixels(raw_dir / reference[acq_id])
        meta, arrays = [], []
        for y in sorted(grouped[acq_id]):
            size = int(grouped[acq_id][y][0]["size"])
            band = np.asarray(pixels[y : y + size])
            for t in grouped[acq_id][y]:
                x = int(t["x"])
                meta.append(t)
                arrays.append(band[:, x : x + size])
                if len(meta) == batch_size:
                    yield meta, np.stack(arrays)
                    meta, arrays = [], []
        if meta:  # on ne mélange jamais deux acquisitions dans un lot
            yield meta, np.stack(arrays)


def progress(step: str, done: int, added: int, total: int, start: float) -> int:
    """Affiche l'avancement tous les 500 éléments environ."""
    new = done + added
    if new // 500 != done // 500 or new == total:
        print(f"{step} : {new} / {total} en {time.time() - start:.0f} s", flush=True)
    return new
