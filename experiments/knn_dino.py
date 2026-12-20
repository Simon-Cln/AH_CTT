"""Expérience : plus proche voisin sur les descripteurs DINOv2 (type PatchCore / AnomalyDINO).

Un modèle DINOv2 gelé décrit chaque tuile par une grille de descripteurs. Pour noter les tuiles
d'un lot, on constitue une mémoire avec des descripteurs de tuiles saines des AUTRES lots
(donc d'autres panneaux), puis on mesure, pour chaque descripteur de la tuile, sa distance au
plus proche descripteur de la mémoire. Le score de la tuile est la moyenne des plus grandes
distances. Aucun entraînement, aucune annotation de défaut utilisée.

Lancer :
    uv run --group ml python experiments/knn_dino.py
puis évaluer avec `defects-eval run` (la commande est affichée à la fin).
"""

import argparse
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import timm
import torch
import torch.nn.functional as F  # noqa: N812

from defect_detection import io
from defect_detection.baselines import make_declaration
from defect_detection.pixels import open_pixels
from defect_detection.splits import current_split

MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)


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


class Describer:
    def __init__(self, model_name: str, input_size: int, device: str):
        self.device = device
        self.input_size = input_size
        self.model = (
            timm.create_model(model_name, pretrained=True, img_size=input_size, num_classes=0)
            .eval()
            .to(device)
        )
        self.prefix = self.model.num_prefix_tokens
        self.mean = torch.tensor(MEAN, device=device).view(1, 3, 1, 1)
        self.std = torch.tensor(STD, device=device).view(1, 3, 1, 1)

    @torch.no_grad()
    def __call__(self, arrays: np.ndarray) -> torch.Tensor:
        """Descripteurs normalisés [B, N, C] des tuiles en niveaux de gris [B, H, W]."""
        x = torch.from_numpy(np.ascontiguousarray(arrays)).to(self.device).float().div(255)
        x = F.interpolate(
            x[:, None], size=self.input_size, mode="bilinear", antialias=True, align_corners=False
        )
        x = (x.expand(-1, 3, -1, -1) - self.mean) / self.std
        tokens = self.model.forward_features(x)[:, self.prefix :]
        return F.normalize(tokens, dim=-1)


def progress(step: str, done: int, added: int, total: int, start: float) -> int:
    """Affiche l'avancement tous les 500 éléments environ."""
    new = done + added
    if new // 500 != done // 500 or new == total:
        print(f"{step} : {new} / {total} en {time.time() - start:.0f} s", flush=True)
    return new


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--raw-dir", default="data/raw")
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--splits-dir", default="splits")
    p.add_argument("--model", default="vit_small_patch14_dinov2.lvd142m")
    p.add_argument("--input-size", type=int, default=448)
    p.add_argument("--per-tile", type=int, default=8, help="descripteurs gardés par tuile saine")
    p.add_argument("--top-fraction", type=float, default=0.01)
    p.add_argument("--batch-size", type=int, default=32)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--name", default="knn-dinov2-s14")
    p.add_argument("--limit", type=int, default=0, help="essai rapide : n tuiles par statut et lot")
    a = p.parse_args()

    raw, out = Path(a.raw_dir), Path(a.out_dir)
    io.ensure_outside(raw, out)
    catalog = io.read_json(out / "catalog.json")
    tiles = io.read_csv(out / "tiles.csv")
    split = current_split(a.splits_dir)
    fold_of = split["folds"]
    tiles = [t for t in tiles if t["status"] in ("healthy", "defective")]
    if a.limit:
        seen: dict[tuple, int] = defaultdict(int)
        kept = []
        for t in tiles:
            key = (fold_of[t["panel_id"]], t["status"])
            seen[key] += 1
            if seen[key] <= a.limit:
                kept.append(t)
        tiles = kept

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    torch.manual_seed(a.seed)
    rng = np.random.default_rng(a.seed)
    describe = Describer(a.model, a.input_size, device)
    print(f"{len(tiles)} tuiles, appareil {device}", flush=True)

    # Passe 1 : mémoire de descripteurs sains, avec le lot d'origine de chacun.
    start = time.time()
    bank, bank_fold = [], []
    healthy = [t for t in tiles if t["status"] == "healthy"]
    done = 0
    for meta, arrays in batches(raw, catalog, healthy, a.batch_size):
        done = progress("mémoire", done, len(meta), len(healthy), start)
        feats = describe(arrays)
        idx = np.stack([rng.choice(feats.shape[1], a.per_tile, replace=False) for _ in meta])
        picked = torch.gather(
            feats, 1, torch.from_numpy(idx).to(device)[..., None].expand(-1, -1, feats.shape[2])
        )
        bank.append(picked.reshape(-1, feats.shape[2]).half().cpu())
        bank_fold += [fold_of[t["panel_id"]] for t in meta for _ in range(a.per_tile)]
    bank_all = torch.cat(bank).to(device).float()
    bank_fold_t = torch.tensor(bank_fold, device=device)
    banks = {k: bank_all[bank_fold_t != k] for k in range(split["n_folds"])}
    print(
        f"mémoire : {len(bank_all)} descripteurs en {time.time() - start:.0f} s ; "
        f"par lot exclu : {[len(b) for b in banks.values()]}",
        flush=True,
    )

    # Passe 2 : chaque tuile est notée contre la mémoire qui exclut son propre lot.
    start = time.time()
    scores = []
    done = 0
    for meta, arrays in batches(raw, catalog, tiles, a.batch_size):
        done = progress("notation", done, len(meta), len(tiles), start)
        feats = describe(arrays)
        memory = banks[fold_of[meta[0]["panel_id"]]]  # un lot = une acquisition = un panneau
        k = max(1, round(a.top_fraction * feats.shape[1]))
        for t, f in zip(meta, feats, strict=True):
            distance = 1 - (f @ memory.T).max(dim=1).values
            scores.append((t["tile_id"], round(float(distance.topk(k).values.mean()), 6)))
    print(f"notation : {len(scores)} tuiles en {time.time() - start:.0f} s", flush=True)

    target = out / "predictions" / a.name
    io.write_csv(target / "scores.csv", ["tile_id", "score"], [list(s) for s in sorted(scores)])
    params = {
        "model": a.model,
        "input_size": a.input_size,
        "per_tile": a.per_tile,
        "top_fraction": a.top_fraction,
        "memory": "tuiles saines des autres lots",
        "limit": a.limit,
    }
    io.write_json(
        target / "declaration.json", make_declaration(a.name, params, a.seed, split["split_id"])
    )
    print(
        f"uv run defects-eval run --scores {target / 'scores.csv'} "
        f"--declaration {target / 'declaration.json'}"
    )


if __name__ == "__main__":
    main()
