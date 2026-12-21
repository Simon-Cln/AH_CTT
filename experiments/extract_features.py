"""Calcule une fois les descripteurs DINOv2 de toutes les tuiles saines et avec défaut.

Les descripteurs sont écrits dans `data/processed/cache/features/<nom>/` (hors git) :
`features.f16` (tableau [tuiles, descripteurs par tuile, dimension], demi-précision) et
`index.json` (ordre des tuiles, forme, modèle). Les expériences suivantes les relisent au lieu
de refaire le calcul, qui prend une douzaine de minutes.

Lancer :
    caffeinate -ims uv run --group ml python experiments/extract_features.py
"""

import argparse
import math
import time
from pathlib import Path

import numpy as np
import torch
from common import Describer, batches, progress

from defect_detection import io


def describe_crops(describe: Describer, arrays: np.ndarray, crops: int) -> torch.Tensor:
    """Descripteurs [B, N, C] ; avec `crops > 1`, chaque tuile est décrite par morceaux.

    La tuile est coupée en `crops x crops` morceaux décrits séparément, puis les grilles sont
    recollées en une seule grille plus fine, dans l'ordre ligne par ligne.
    """
    if crops == 1:
        return describe(arrays)
    b, h, w = arrays.shape
    ch, cw = h // crops, w // crops
    parts = [
        arrays[:, i * ch : (i + 1) * ch, j * cw : (j + 1) * cw]
        for i in range(crops)
        for j in range(crops)
    ]
    feats = [describe(part) for part in parts]  # crops² appels de B images
    g = math.isqrt(feats[0].shape[1])
    c = feats[0].shape[2]
    rows = [
        torch.cat([feats[i * crops + j].reshape(b, g, g, c) for j in range(crops)], dim=2)
        for i in range(crops)
    ]
    return torch.cat(rows, dim=1).reshape(b, (g * crops) ** 2, c)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--raw-dir", default="data/raw")
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--model", default="vit_small_patch14_dinov2.lvd142m")
    p.add_argument("--input-size", type=int, default=448)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--crops", type=int, default=1, help="découpe chaque tuile en crops x crops")
    p.add_argument("--name", default=None)
    a = p.parse_args()
    a.name = a.name or f"dinov2-s14-{a.input_size}" + (f"-x{a.crops}" if a.crops > 1 else "")

    raw, out = Path(a.raw_dir), Path(a.out_dir)
    io.ensure_outside(raw, out)
    catalog = io.read_json(out / "catalog.json")
    tiles = [t for t in io.read_csv(out / "tiles.csv") if t["status"] in ("healthy", "defective")]
    target = out / "cache" / "features" / a.name
    target.mkdir(parents=True, exist_ok=True)

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    describe = Describer(a.model, a.input_size, device)
    features = None
    ids: list[str] = []
    start = time.time()
    done = 0
    for meta, arrays in batches(raw, catalog, tiles, a.batch_size):
        feats = describe_crops(describe, arrays, a.crops).half().cpu().numpy()
        if features is None:
            shape = (len(tiles), feats.shape[1], feats.shape[2])
            features = np.lib.format.open_memmap(
                target / "features.f16.npy", mode="w+", dtype=np.float16, shape=shape
            )
        features[done : done + len(meta)] = feats
        ids += [t["tile_id"] for t in meta]
        done = progress("descripteurs", done, len(meta), len(tiles), start)
    features.flush()
    io.write_json(
        target / "index.json",
        {
            "tile_ids": ids,
            "shape": list(features.shape),
            "model": a.model,
            "input_size": a.input_size,
            "crops": a.crops,
        },
    )
    print(f"écrit : {target} ({features.nbytes / 1e9:.1f} Go)")


if __name__ == "__main__":
    main()
