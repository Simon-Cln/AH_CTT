"""Page locale d'aperçu : vues d'ensemble des scans et exemples de tuiles par statut.

Lancer :
    uv run python experiments/apercu.py F_1-03 C_3-02
puis ouvrir `data/processed/apercu/index.html`. Rien ne sort de `data/processed`.
"""

import html
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from defect_detection import io
from defect_detection.matching import thumbnail
from defect_detection.pixels import open_pixels

RAW, OUT = Path("data/raw"), Path("data/processed")
DEST = OUT / "apercu"
DEST.mkdir(parents=True, exist_ok=True)
COLORS = {
    "defective": (230, 60, 60),
    "healthy": (60, 190, 110),
    "unverified": (240, 180, 40),
    "out_of_part": (110, 110, 120),
}
NAMES = {
    "defective": "avec défaut",
    "healthy": "saine",
    "unverified": "non vérifiée",
    "out_of_part": "hors pièce",
}
catalog = io.read_json(OUT / "catalog.json")
ann = io.read_json(OUT / "annotations.json")["acquisitions"]
tiles = io.read_csv(OUT / "tiles.csv")
links = io.read_csv(OUT / "tile_defects.csv")
acqs = {a["acquisition_id"]: a for a in catalog["acquisitions"]}
by_acq = defaultdict(list)
for t in tiles:
    by_acq[t["acquisition_id"]].append(t)
defects = {d["defect_id"]: d for a in ann.values() for d in a["defects"]}
tile_defects = defaultdict(list)
for link in links:
    tile_defects[link["tile_id"]].append(defects[link["defect_id"]])


def num(n):
    return f"{n:,}".replace(",", "\u202f")


def stretch(a):
    a = a.astype(np.float32)
    lo, hi = np.percentile(a, [0.5, 99.5])
    return np.clip((a - lo) / max(hi - lo, 1) * 255, 0, 255).astype(np.uint8)


def overview(acq_id):
    a = acqs[acq_id]
    th = thumbnail(RAW / a["reference"], OUT / "cache")
    f = a["width"] / th.shape[1]
    im = Image.fromarray(stretch(th)).convert("RGB")
    over = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(over)
    stride = 768
    for t in by_acq[acq_id]:
        x, y = int(t["x"]), int(t["y"])
        d.rectangle(
            [x / f, y / f, (x + stride) / f - 1, (y + stride) / f - 1],
            fill=(*COLORS[t["status"]], 70),
            outline=(*COLORS[t["status"]], 150),
        )
    im = Image.alpha_composite(im.convert("RGBA"), over).convert("RGB")
    d = ImageDraw.Draw(im)
    for df in ann[acq_id]["defects"]:
        x0, y0, x1, y1 = df["bbox"]
        d.rectangle(
            [x0 / f - 3, y0 / f - 3, x1 / f + 3, y1 / f + 3], outline=(255, 255, 255), width=2
        )
    if im.size[1] > im.size[0]:
        im = im.rotate(90, expand=True)  # affichage en paysage
    im.thumbnail((2400, 2400))
    p = DEST / f"vue_{acq_id}.jpg"
    im.save(p, quality=85)
    return p.name


def tile_image(pixels, t):
    x, y, s = int(t["x"]), int(t["y"]), int(t["size"])
    a = np.asarray(pixels[y : y + s, x : x + s])
    k = 4
    small = a.reshape(s // k, k, s // k, k).mean(axis=(1, 3))
    im = Image.fromarray(stretch(small)).convert("RGB")
    d = ImageDraw.Draw(im)
    for df in tile_defects[t["tile_id"]]:
        pts = [((px - x) / k, (py - y) / k) for px, py in df["points"]]
        if df["shape_type"] == "linestrip" or len(pts) < 3:
            d.line(pts, fill=(255, 60, 60), width=2)
        else:
            d.line(pts + [pts[0]], fill=(255, 60, 60), width=2)
    p = DEST / f"tuile_{t['tile_id']}.jpg"
    im.save(p, quality=88)
    return p.name


def samples(acq_id, per_status=8):
    pixels = open_pixels(RAW / acqs[acq_id]["reference"])
    rng = np.random.default_rng(0)
    out = {}
    for status in COLORS:
        ts = [t for t in by_acq[acq_id] if t["status"] == status]
        if status == "defective":
            ts.sort(key=lambda t: -int(t["n_defects"]))
        elif ts:
            ts = [
                ts[i] for i in sorted(rng.choice(len(ts), min(per_status, len(ts)), replace=False))
            ]
        out[status] = [(tile_image(pixels, t), t) for t in ts[:per_status]]
    return out


def legend():
    return "".join(
        f'<span class="chip"><i style="background:rgb{COLORS[s]}"></i>{NAMES[s]}</span>'
        for s in COLORS
    )


parts = []
for acq_id in sys.argv[1:]:
    a = acqs[acq_id]
    c = Counter(t["status"] for t in by_acq[acq_id])
    flags = ", ".join(a["flags"] + ann[acq_id]["flags"]) or "aucun"
    labels = Counter(d["label"] for d in ann[acq_id]["defects"])
    parts.append(
        f"<section><h2>{acq_id} <small>panneau {a['panel_id']}</small></h2>"
        f'<p class="meta">Image de référence : <code>{html.escape(a["reference"])}</code> · {a["width"]} × {a["height"]} px · signalements : {html.escape(flags)}<br>'
        f"Tuiles : {' · '.join(f'{c[s]} {NAMES[s]}' for s in COLORS)}<br>Défauts annotés : {', '.join(f'{n} {lab}' for lab, n in labels.most_common()) or 'aucun'}</p>"
        f'<h3>Vue d\'ensemble</h3><p class="note">Scan réduit, couché sur le côté. Chaque case est une tuile, colorée selon son statut ; les cadres blancs sont les défauts annotés.</p>'
        f'<div class="legend">{legend()}</div><a href="{overview(acq_id)}"><img class="wide" src="vue_{acq_id}.jpg" alt="Vue d\'ensemble de {acq_id}"></a>'
    )
    for status, items in samples(acq_id).items():
        if not items:
            continue
        parts.append(
            f'<h3><i class="dot" style="background:rgb{COLORS[status]}"></i>Tuiles « {NAMES[status]} »</h3><div class="grid">'
            + "".join(
                f'<figure><img src="{n}" alt="Tuile {t["tile_id"]}"><figcaption>x {t["x"]}, y {t["y"]}'
                + (f" · {html.escape(t['labels'].replace('|', ', '))}" if t["labels"] else "")
                + "</figcaption></figure>"
                for n, t in items
            )
            + "</div>"
        )
    parts.append("</section>")
    print("fait :", acq_id, flush=True)

status = Counter(t["status"] for t in tiles)
page = f"""<!doctype html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aperçu du socle de données</title>
<style>
:root {{ color-scheme: dark; }} * {{ box-sizing: border-box; }}
body {{ margin: 0; padding: 32px clamp(16px, 4vw, 56px) 80px; background: #16181c; color: #e6e8eb; font: 15px/1.55 -apple-system, "Helvetica Neue", sans-serif; }}
h1 {{ font-size: 26px; margin: 0 0 6px; }} h2 {{ font-size: 21px; margin: 56px 0 6px; padding-top: 24px; border-top: 1px solid #2c3037; }}
h2 small {{ color: #8b929c; font-weight: 400; font-size: 14px; margin-left: 8px; }} h3 {{ font-size: 15px; margin: 28px 0 8px; }}
p {{ margin: 0 0 10px; max-width: 78ch; }} .meta, .note {{ color: #a3aab4; font-size: 13.5px; }} code {{ background: #23262c; padding: 1px 5px; border-radius: 4px; font-size: 12.5px; }}
.stats {{ display: flex; flex-wrap: wrap; gap: 12px; margin: 18px 0 4px; }} .stat {{ background: #1e2126; border: 1px solid #2c3037; border-radius: 8px; padding: 10px 16px; }}
.stat b {{ display: block; font-size: 22px; }} .stat span {{ color: #a3aab4; font-size: 12.5px; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 14px; margin: 8px 0 12px; font-size: 13px; color: #c4c9d0; }} .chip i, .dot {{ display: inline-block; width: 11px; height: 11px; border-radius: 3px; margin-right: 6px; }}
img.wide {{ width: 100%; height: auto; border-radius: 6px; border: 1px solid #2c3037; display: block; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 12px; }} figure {{ margin: 0; }}
figure img {{ width: 100%; height: auto; display: block; border-radius: 5px; border: 1px solid #2c3037; }} figcaption {{ font-size: 12px; color: #8b929c; margin-top: 4px; }}
</style>
<h1>Aperçu du socle de données</h1>
<p class="meta">Page locale, générée à partir de <code>data/processed</code>. Les images ne quittent pas ce poste.</p>
<div class="stats"><div class="stat"><b>{len(catalog["panels"])}</b><span>panneaux</span></div><div class="stat"><b>{sum(a["kind"] == "scan" for a in catalog["acquisitions"])}</b><span>scans distincts</span></div>
<div class="stat"><b>{len(defects)}</b><span>défauts annotés</span></div><div class="stat"><b>{num(len(tiles))}</b><span>tuiles</span></div>
{"".join(f'<div class="stat"><b>{num(status[s])}</b><span><i class="dot" style="background:rgb{COLORS[s]}"></i>{NAMES[s]}</span></div>' for s in COLORS)}</div>
<p class="note">Chaque tuile fait 1 024 px de côté, affichée ici réduite 4 fois. Les contours rouges sont les annotations.</p>
{"".join(parts)}</html>"""
(DEST / "index.html").write_text(page, encoding="utf-8")
print(DEST / "index.html")
