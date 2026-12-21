"""Carte de détection sur un scan entier.

Applique le classifieur d'un lot à toutes les tuiles d'un scan de ce lot (le classifieur n'a vu
aucune tuile de ce panneau), y compris les tuiles non vérifiées, et assemble les réponses en une
carte posée sur le scan réduit. Les défauts annotés sont encadrés pour comparaison.

Lancer, après `probe_dino.py` :
    uv run --group ml python experiments/carte.py --method probe-dinov2-s14 --acquisition C_3-02
L'image est écrite dans `data/processed/cartes/<méthode>/`. Rien ne sort de `data/processed`.
"""

import argparse
import math
import time
from pathlib import Path

import numpy as np
import torch
from common import Describer, batches, progress
from extract_features import describe_crops
from PIL import Image, ImageDraw

from defect_detection import io
from defect_detection.evaluation import group_of
from defect_detection.matching import thumbnail


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--raw-dir", default="data/raw")
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--method", required=True)
    p.add_argument("--acquisition", required=True, nargs="+")
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--low", type=float, default=97.0, help="centile où la couleur commence")
    p.add_argument("--high", type=float, default=99.9, help="centile de la couleur maximale")
    a = p.parse_args()

    raw, out = Path(a.raw_dir), Path(a.out_dir)
    io.ensure_outside(raw, out)
    pred = out / "predictions" / a.method
    declaration = io.read_json(pred / "declaration.json")
    weights = np.load(pred / "weights.npz")
    index = io.read_json(
        out / "cache" / "features" / declaration["params"]["features"] / "index.json"
    )
    split = io.read_json(Path("splits") / f"split-{declaration['split_id']}.json")
    catalog = io.read_json(out / "catalog.json")
    acqs = {q["acquisition_id"]: q for q in catalog["acquisitions"]}
    annotations = io.read_json(out / "annotations.json")["acquisitions"]
    all_tiles = io.read_csv(out / "tiles.csv")

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    describe = Describer(index["model"], index["input_size"], device)
    crops = index.get("crops", 1)
    target = out / "cartes" / a.method
    target.mkdir(parents=True, exist_ok=True)

    for acq_id in a.acquisition:
        acq = acqs[acq_id]
        fold = split["folds"][acq["panel_id"]]
        w = torch.from_numpy(weights[f"w{fold}"]).to(device)
        b = torch.from_numpy(weights[f"b{fold}"]).to(device)
        tiles = [
            t for t in all_tiles if t["acquisition_id"] == acq_id and t["status"] != "out_of_part"
        ]
        size = int(tiles[0]["size"])

        # Carte des réponses à la résolution des cases ; là où des tuiles se chevauchent, on
        # garde la réponse la plus forte.
        grid = None
        heat = None
        start, done = time.time(), 0
        for meta, arrays in batches(raw, catalog, tiles, a.batch_size):
            logits = (describe_crops(describe, arrays, crops) @ w + b).cpu().numpy()
            if heat is None:
                grid = math.isqrt(logits.shape[1])
                cell = size // grid
                heat = np.full((acq["height"] // cell + 1, acq["width"] // cell + 1), -np.inf)
            for t, values in zip(meta, logits, strict=True):
                i, j = int(t["y"]) // cell, int(t["x"]) // cell
                view = heat[i : i + grid, j : j + grid]
                np.maximum(
                    view, values.reshape(grid, grid)[: view.shape[0], : view.shape[1]], out=view
                )
            done = progress(acq_id, done, len(meta), len(tiles), start)

        seen = np.isfinite(heat)
        lo, hi = np.percentile(heat[seen], [a.low, a.high])
        strength = np.where(seen, np.clip((heat - lo) / max(hi - lo, 1e-6), 0, 1), 0)

        # Fond : scan réduit ; par-dessus : réponse en rouge, annotations en jaune.
        thumb = thumbnail(raw / acq["reference"], out / "cache")
        scale = acq["width"] / thumb.shape[1]
        p_lo, p_hi = np.percentile(thumb, [0.5, 99.5])
        base = np.clip((thumb - p_lo) / max(p_hi - p_lo, 1) * 255, 0, 255)
        layer = (
            np.asarray(
                Image.fromarray((strength * 255).astype(np.uint8)).resize(
                    (thumb.shape[1], thumb.shape[0]), Image.NEAREST
                ),
                dtype=np.float32,
            )
            / 255
        )
        rgb = np.stack(
            [base + (255 - base) * layer, base * (1 - 0.8 * layer), base * (1 - 0.8 * layer)], -1
        )
        im = Image.fromarray(rgb.astype(np.uint8))
        draw = ImageDraw.Draw(im)
        for d in annotations.get(acq_id, {}).get("defects", []):
            x0, y0, x1, y1 = (v / scale for v in d["bbox"])
            color = (255, 220, 60) if group_of(d["label"]) == "corrosion" else (90, 200, 255)
            draw.rectangle([x0 - 4, y0 - 4, x1 + 4, y1 + 4], outline=color, width=2)
        if im.size[1] > im.size[0]:
            im = im.rotate(90, expand=True)  # affichage en paysage
        path = target / f"{acq_id}.jpg"
        im.save(path, quality=88)
        print(f"écrit : {path}", flush=True)


if __name__ == "__main__":
    main()
