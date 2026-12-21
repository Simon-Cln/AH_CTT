"""Planche : petits défauts de corrosion retrouvés et manqués (au bon endroit, à 5 %).

Lancer, après une évaluation avec --points :
    uv run python experiments/petits_defauts.py probe-dinov2-s14-eq data/processed/apercu
Les deux planches sont écrites dans le dossier donné, qui doit rester sous `data/processed`.
"""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from defect_detection import io
from defect_detection.evaluation import group_of
from defect_detection.pixels import open_pixels

OUT = "data/processed"
method = sys.argv[1]
TOL = 32
res = io.read_json(f"{OUT}/evaluations/{method}-15ec7bc4d0fb/results.json")
cut = {
    s["acquisition_id"]: next(p["threshold"] for p in s["operating_points"] if p["fa_rate"] == 0.05)
    for s in res["localized"]["scans"]
}
tiles = {t["tile_id"]: t for t in io.read_csv(f"{OUT}/tiles.csv")}
pts = defaultdict(list)
for r in io.read_csv(f"{OUT}/predictions/{method}/points.csv"):
    t = tiles[r["tile_id"]]
    if t["acquisition_id"] in cut and t["status"] in ("healthy", "defective"):
        pts[t["acquisition_id"]].append(
            (int(t["x"]) + float(r["x"]), int(t["y"]) + float(r["y"]), float(r["score"]))
        )
pts = {k: np.array(v) for k, v in pts.items()}
cat = io.read_json(f"{OUT}/catalog.json")
ref = {a["acquisition_id"]: a for a in cat["acquisitions"]}
ann = io.read_json(f"{OUT}/annotations.json")["acquisitions"]
found, missed = [], []
for acq, a in sorted(ann.items()):
    if acq not in cut:
        continue
    for d in a["defects"]:
        x0, y0, x1, y1 = d["bbox"]
        if group_of(d["label"]) != "corrosion" or max(x1 - x0, y1 - y0) >= 100:
            continue
        p = pts[acq]
        inside = (
            (p[:, 0] >= x0 - TOL)
            & (p[:, 0] <= x1 + TOL)
            & (p[:, 1] >= y0 - TOL)
            & (p[:, 1] <= y1 + TOL)
        )
        best = float(p[inside, 2].max()) if inside.any() else -np.inf
        (found if best > cut[acq] else missed).append((acq, d))
print(
    "petits défauts retrouvés",
    len(found),
    "manqués",
    len(missed),
    "| par scan manqués:",
    dict(sorted(__import__("collections").Counter(a for a, _ in missed).items())),
)


def crop(acq, d, half=192):
    px = open_pixels(Path("data/raw") / ref[acq]["reference"])
    h, w = px.shape
    x0, y0, x1, y1 = d["bbox"]
    cx, cy = int((x0 + x1) / 2), int((y0 + y1) / 2)
    ax, ay = min(max(cx - half, 0), w - 2 * half), min(max(cy - half, 0), h - 2 * half)
    a = np.asarray(px[ay : ay + 2 * half, ax : ax + 2 * half]).astype(np.float32)
    lo, hi = np.percentile(a, [0.5, 99.5])
    im = Image.fromarray(
        np.clip((a - lo) / max(hi - lo, 1) * 255, 0, 255).astype(np.uint8)
    ).convert("RGB")
    dr = ImageDraw.Draw(im)
    dr.rectangle(
        [x0 - ax - 3, y0 - ay - 3, x1 - ax + 3, y1 - ay + 3], outline=(255, 220, 60), width=2
    )
    dr.text((4, 4), acq, fill=(255, 255, 0))
    return im


rng = np.random.default_rng(0)


def pick(lst, n=12):
    return [lst[i] for i in sorted(rng.choice(len(lst), min(n, len(lst)), replace=False))]


for name, lst in (("retrouves", found), ("manques", missed)):
    sel = pick(lst)
    sheet = Image.new("RGB", (6 * 388, 2 * 388), (20, 20, 22))
    for i, (acq, d) in enumerate(sel):
        sheet.paste(crop(acq, d), ((i % 6) * 388 + 2, (i // 6) * 388 + 2))
    sheet.save(f"{sys.argv[2]}/petits_{name}.png")
