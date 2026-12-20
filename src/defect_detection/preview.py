"""Vignettes de contrôle visuel : chaque défaut découpé avec son contour."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .pixels import open_pixels

MAX_SIDE = 768  # côté maximal d'une vignette


def write_previews(
    raw_dir: str | Path, acquisition: dict, defects: list[dict], out_dir: str | Path, limit: int
) -> list[Path]:
    """Écrit au plus `limit` vignettes, réparties sur l'ensemble des défauts."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pixels = open_pixels(Path(raw_dir) / acquisition["reference"])
    h, w = pixels.shape
    if len(defects) > limit > 0:
        step = len(defects) / limit
        defects = [defects[int(i * step)] for i in range(limit)]
    written = []
    for d in defects:
        x0, y0, x1, y1 = d["bbox"]
        margin = max(128, int(max(x1 - x0, y1 - y0)))
        cx0, cy0 = max(0, int(x0) - margin), max(0, int(y0) - margin)
        cx1, cy1 = min(w, int(x1) + margin), min(h, int(y1) + margin)
        crop = np.asarray(pixels[cy0:cy1, cx0:cx1]).astype(np.float32)
        lo, hi = np.percentile(crop, [1, 99])
        crop = np.clip((crop - lo) / max(hi - lo, 1.0) * 255, 0, 255).astype(np.uint8)
        im = Image.fromarray(crop).convert("RGB")
        scale = min(1.0, MAX_SIDE / max(im.size))
        if scale < 1.0:
            im = im.resize((max(1, int(im.size[0] * scale)), max(1, int(im.size[1] * scale))))
        pts = [((x - cx0) * scale, (y - cy0) * scale) for x, y in d["points"]]
        draw = ImageDraw.Draw(im)
        if d["shape_type"] == "linestrip" or len(pts) < 3:
            draw.line(pts, fill=(255, 0, 0), width=2)
        else:
            draw.line(pts + [pts[0]], fill=(255, 0, 0), width=2)
        path = out_dir / f"{d['defect_id']}_{d['label']}.png"
        im.save(path)
        written.append(path)
    return written
