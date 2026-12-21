"""Défauts de corrosion retrouvés au bon endroit, selon leur taille et la nature de l'annotation.

Lancer, après une évaluation avec --points :
    uv run python experiments/par_taille.py probe-dinov2-s14-eq
"""

import sys
from collections import defaultdict

import numpy as np

from defect_detection import io
from defect_detection.evaluation import group_of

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
ann = io.read_json(f"{OUT}/annotations.json")["acquisitions"]
rows = []
for acq, a in ann.items():
    if acq not in cut:
        continue
    for d in a["defects"]:
        if group_of(d["label"]) != "corrosion":
            continue
        x0, y0, x1, y1 = d["bbox"]
        p = pts[acq]
        inside = (
            (p[:, 0] >= x0 - TOL)
            & (p[:, 0] <= x1 + TOL)
            & (p[:, 1] >= y0 - TOL)
            & (p[:, 1] <= y1 + TOL)
        )
        found = bool(inside.any() and p[inside, 2].max() > cut[acq])
        rows.append((max(x1 - x0, y1 - y0), d["shape_type"], found))
print(method, "| total", len(rows), "retrouvés", sum(r[2] for r in rows))
for name, lo, hi in (
    ("moins de 100 px", 0, 100),
    ("100 à 300 px", 100, 300),
    ("300 à 1 000 px", 300, 1000),
    ("plus de 1 000 px", 1000, 1e9),
):
    sel = [r for r in rows if lo <= r[0] < hi]
    print(
        f"  {name:18s} {sum(r[2] for r in sel):3d} / {len(sel):3d}"
        + (f"  ({100 * sum(r[2] for r in sel) / len(sel):.0f} %)" if sel else "")
    )
for kind in ("rectangle", "polygon", "linestrip"):
    sel = [r for r in rows if r[1] == kind]
    if sel:
        n_found = sum(r[2] for r in sel)
        print(
            f"  {kind:18s} {n_found:3d} / {len(sel):3d}  ({100 * n_found / len(sel):.0f} %)  "
            f"taille médiane {np.median([r[0] for r in sel]):.0f} px"
        )
