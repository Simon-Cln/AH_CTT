"""Page locale de revue des fausses alarmes d'un classifieur.

Pour chaque scan mesurable, montre les tuiles « saines » les plus suspectes selon le modèle,
avec les cases qui ont déclenché le score. On y coche ce qu'on voit réellement (corrosion,
autre défaut, sain), puis on exporte les réponses en CSV. La page est destinée à l'annotateur ou
à un expert métier : l'annotation ne couvrant que les plus gros défauts, une partie de ces
« fausses alarmes » sont de vrais défauts.

Lancer, après `probe_dino.py` :
    uv run --group ml python experiments/revue.py --method probe-dinov2-s14
puis ouvrir `data/processed/revue/<méthode>/index.html`. Rien ne sort de `data/processed`.
"""

import argparse
import html
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from defect_detection import io
from defect_detection.evaluation import group_of
from defect_detection.pixels import open_pixels

SHRINK = 2  # la tuile de 1 024 px est affichée à 512 px
TOP_CELLS = 10

PAGE = """<!doctype html><html lang="fr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Revue des fausses alarmes : __METHOD__</title>
<style>
:root { color-scheme: dark; } * { box-sizing: border-box; }
body { margin: 0; padding: 28px clamp(16px, 4vw, 48px) 110px; background: #16181c; color: #e6e8eb;
  font: 15px/1.55 -apple-system, "Helvetica Neue", sans-serif; }
h1 { font-size: 24px; margin: 0 0 6px; } h2 { font-size: 18px; margin: 40px 0 6px; }
p { margin: 0 0 10px; max-width: 80ch; } .note { color: #a3aab4; font-size: 13.5px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 18px; }
.card { background: #1e2126; border: 1px solid #2c3037; border-radius: 8px; padding: 10px; }
.card img { width: 100%; height: auto; display: block; border-radius: 5px; cursor: zoom-in; }
.card .meta { font-size: 12.5px; color: #a3aab4; margin: 6px 0; }
.choices { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.choices label { display: block; padding: 7px 8px; border: 1px solid #353a42; border-radius: 6px;
  font-size: 13px; cursor: pointer; }
.choices input { position: absolute; opacity: 0; }
.choices input:checked + span { font-weight: 600; }
.choices label:has(input:checked) { border-color: #6ea8fe; background: #24324a; }
.choices label:has(input:focus-visible) { outline: 2px solid #6ea8fe; outline-offset: 2px; }
.bar { position: fixed; left: 0; right: 0; bottom: 0; background: #1e2126; padding: 12px 24px;
  border-top: 1px solid #2c3037; display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
button { font: inherit; padding: 8px 16px; border-radius: 6px; border: 1px solid #6ea8fe;
  background: #2a4a7f; color: #fff; cursor: pointer; }
button.ghost { background: none; border-color: #4a505a; color: #c4c9d0; }
dialog { border: 0; padding: 0; background: #000; max-width: 96vw; }
dialog img { display: block; max-width: 96vw; max-height: 92vh; }
dialog::backdrop { background: rgba(0, 0, 0, .8); }
</style>
<h1>Revue des fausses alarmes : __METHOD__</h1>
<p class="note">Page locale. Les images ne quittent pas ce poste. Les réponses sont gardées dans
ce navigateur et s'exportent en CSV.</p>
<p>Cette page s'adresse à l'annotateur ou à un expert des défauts de surface. Ces tuiles n'ont
<strong>aucun défaut annoté</strong>, mais le modèle les juge suspectes. Pour chacune, indiquez
ce que vous voyez réellement. Un clic sur l'image l'agrandit.</p>
<p class="note">Les cadres bleus marquent toujours les dix zones où le modèle réagit le plus
dans la tuile, même quand cette réaction est faible : un cadre ne signifie pas qu'il y a un
défaut à cet endroit.</p>
<h2>Repère : de la corrosion annotée, bien notée par le modèle</h2>
<p class="note">Contour jaune : l'annotation. À titre de comparaison, sans question.</p>
<div class="grid">__EXAMPLES__</div>
<h2>À juger : __COUNT__ tuiles sans annotation</h2>
<div class="grid">__CARDS__</div>
<div class="bar"><span id="count"></span>
<button id="export">Exporter les réponses (CSV)</button>
<button id="reset" class="ghost">Tout effacer</button></div>
<dialog id="zoom"><img alt=""></dialog>
<script>
const KEY = "revue-__METHOD__";
const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
const cards = [...document.querySelectorAll("[data-tile]")];
function refresh() {
  const done = cards.filter(c => saved[c.dataset.tile]).length;
  document.getElementById("count").textContent = done + " / " + cards.length + " tuiles jugées";
}
cards.forEach(card => {
  card.querySelectorAll("input").forEach(input => {
    if (saved[card.dataset.tile] === input.value) input.checked = true;
    input.addEventListener("change", () => {
      saved[card.dataset.tile] = input.value;
      localStorage.setItem(KEY, JSON.stringify(saved));
      refresh();
    });
  });
});
document.getElementById("export").addEventListener("click", () => {
  const rows = ["tile_id,verdict"].concat(
    cards.map(c => c.dataset.tile + "," + (saved[c.dataset.tile] || "")));
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([rows.join("\\n") + "\\n"], {type: "text/csv"}));
  link.download = "revue-__METHOD__.csv";
  link.click();
});
document.getElementById("reset").addEventListener("click", () => {
  for (const k of Object.keys(saved)) delete saved[k];
  localStorage.removeItem(KEY);
  document.querySelectorAll("input:checked").forEach(i => { i.checked = false; });
  refresh();
});
const zoom = document.getElementById("zoom");
document.querySelectorAll(".card img").forEach(img => img.addEventListener("click", () => {
  zoom.querySelector("img").src = img.src;
  zoom.showModal();
}));
zoom.addEventListener("click", () => zoom.close());
refresh();
</script></html>
"""

VERDICTS = [
    ("corrosion", "Corrosion"),
    ("autre_defaut", "Autre défaut"),
    ("sain", "Rien d'anormal"),
    ("incertain", "Je ne sais pas"),
]


def render(pixels, tile: dict, cells: np.ndarray, grid: int, contours: list) -> Image.Image:
    """Tuile réduite, contrastée, avec les cases les plus fortes et les annotations éventuelles."""
    x, y, size = int(tile["x"]), int(tile["y"]), int(tile["size"])
    a = np.asarray(pixels[y : y + size, x : x + size])
    a = a.reshape(size // SHRINK, SHRINK, size // SHRINK, SHRINK).mean(axis=(1, 3))
    lo, hi = np.percentile(a, [0.5, 99.5])
    a = np.clip((a - lo) / max(hi - lo, 1.0) * 255, 0, 255).astype(np.uint8)
    im = Image.fromarray(a).convert("RGB")
    draw = ImageDraw.Draw(im)
    cell = size / grid / SHRINK
    for c in cells:
        i, j = divmod(int(c), grid)
        draw.rectangle(
            [j * cell, i * cell, (j + 1) * cell - 1, (i + 1) * cell - 1],
            outline=(80, 170, 255),
            width=2,
        )
    for points in contours:
        pts = [((px - x) / SHRINK, (py - y) / SHRINK) for px, py in points]
        draw.line(pts + [pts[0]], fill=(255, 220, 60), width=2)
    return im


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--raw-dir", default="data/raw")
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--method", required=True)
    p.add_argument("--per-scan", type=int, default=3, help="tuiles à juger par scan mesurable")
    p.add_argument("--examples", type=int, default=6)
    a = p.parse_args()

    raw, out = Path(a.raw_dir), Path(a.out_dir)
    pred = out / "predictions" / a.method
    declaration = io.read_json(pred / "declaration.json")
    result = io.read_json(
        out / "evaluations" / f"{a.method}-{declaration['split_id']}/results.json"
    )
    scores = {r["tile_id"]: float(r["score"]) for r in io.read_csv(pred / "scores.csv")}
    weights = np.load(pred / "weights.npz")
    source = out / "cache" / "features" / declaration["params"]["features"]
    index = io.read_json(source / "index.json")
    features = np.load(source / "features.f16.npy", mmap_mode="r")
    row_of = {t: n for n, t in enumerate(index["tile_ids"])}
    grid = math.isqrt(features.shape[1])

    catalog = io.read_json(out / "catalog.json")
    reference = {q["acquisition_id"]: q["reference"] for q in catalog["acquisitions"]}
    tiles = {t["tile_id"]: t for t in io.read_csv(out / "tiles.csv")}
    annotations = io.read_json(out / "annotations.json")["acquisitions"]
    defects = {d["defect_id"]: d for q in annotations.values() for d in q["defects"]}
    links = defaultdict(list)
    for link in io.read_csv(out / "tile_defects.csv"):
        links[link["tile_id"]].append(defects[link["defect_id"]])
    fold_of = result["split"]["folds"]

    def top_cells(tile_id: str) -> np.ndarray:
        k = fold_of[tiles[tile_id]["panel_id"]]
        f = np.asarray(features[row_of[tile_id]], dtype=np.float32)
        return np.argsort(f @ weights[f"w{k}"] + weights[f"b{k}"])[-TOP_CELLS:]

    target = out / "revue" / a.method
    target.mkdir(parents=True, exist_ok=True)
    measurable = [s["acquisition_id"] for s in result["scans"] if s["measurable"]]
    by_scan = defaultdict(list)
    for tile_id in scores:
        by_scan[tiles[tile_id]["acquisition_id"]].append(tile_id)

    cards, examples = [], []
    for scan in measurable:
        pixels = open_pixels(raw / reference[scan])
        healthy = sorted(
            (t for t in by_scan[scan] if tiles[t]["status"] == "healthy"), key=lambda t: -scores[t]
        )
        for rank, tile_id in enumerate(healthy[: a.per_scan], start=1):
            name = f"{tile_id}.jpg"
            render(pixels, tiles[tile_id], top_cells(tile_id), grid, []).save(
                target / name, quality=88
            )
            choices = "".join(
                f'<label><input type="radio" name="{tile_id}" value="{v}">'
                f"<span>{label}</span></label>"
                for v, label in VERDICTS
            )
            cards.append(
                f'<div class="card" data-tile="{tile_id}"><img src="{name}" alt="Tuile {tile_id}">'
                f'<div class="meta">{html.escape(scan)} · x {tiles[tile_id]["x"]}, y '
                f"{tiles[tile_id]['y']} · {rank}<sup>e</sup> plus suspecte sur {len(healthy)}</div>"
                f'<div class="choices">{choices}</div></div>'
            )
        corroded = sorted(
            (
                t
                for t in by_scan[scan]
                if any(group_of(d["label"]) == "corrosion" for d in links[t])
            ),
            key=lambda t: -scores[t],
        )
        if corroded and len(examples) < a.examples:
            tile_id = corroded[0]
            name = f"exemple_{tile_id}.jpg"
            contours = [d["points"] for d in links[tile_id]]
            render(pixels, tiles[tile_id], top_cells(tile_id), grid, contours).save(
                target / name, quality=88
            )
            examples.append(
                f'<div class="card"><img src="{name}" alt="Exemple de corrosion annotée">'
                f'<div class="meta">{html.escape(scan)}</div></div>'
            )
        print(f"fait : {scan}", flush=True)

    page = (
        PAGE.replace("__METHOD__", html.escape(a.method))
        .replace("__EXAMPLES__", "".join(examples))
        .replace("__COUNT__", str(len(cards)))
        .replace("__CARDS__", "".join(cards))
    )
    (target / "index.html").write_text(page, encoding="utf-8")
    print(target / "index.html")


if __name__ == "__main__":
    main()
