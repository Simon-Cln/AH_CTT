"""Expérience : petite tête de segmentation sur les descripteurs DINOv2.

Là où `probe_dino.py` note chaque case isolément, cette tête (deux convolutions 3 x 3) regarde
aussi les cases voisines. Pour noter les tuiles d'un lot, elle est apprise sur les AUTRES lots :

- positives : cases recouvertes par une boîte de défaut de corrosion, chaque défaut pesant autant ;
- négatives : toutes les cases des tuiles saines ;
- ignorées : le reste des tuiles avec défaut (ni positif ni négatif : l'annotation est incomplète).

Le score d'une tuile est la moyenne de ses réponses les plus fortes ; les dix plus fortes sont
exportées comme réactions localisées. Tous les réglages sont fixés avant de voir les résultats.

Lancer :
    caffeinate -ims uv run --group ml python experiments/seghead_dino.py
"""

import argparse
import math
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from probe_dino import positive_cells
from torch import nn

from defect_detection import io
from defect_detection.baselines import make_declaration
from defect_detection.evaluation import group_of
from defect_detection.splits import current_split


class Head(nn.Module):
    def __init__(self, channels: int, hidden: int, dropout: float):
        super().__init__()
        self.net = nn.Sequential(
            nn.Dropout2d(dropout),
            nn.Conv2d(channels, hidden, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden, hidden, 3, padding=1),
            nn.GELU(),
            nn.Conv2d(hidden, 1, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:  # [B, C, G, G] -> [B, G, G]
        return self.net(x).squeeze(1)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out-dir", default="data/processed")
    p.add_argument("--splits-dir", default="splits")
    p.add_argument("--features", default="dinov2-s14-448")
    p.add_argument("--hidden", type=int, default=128)
    p.add_argument("--dropout", type=float, default=0.1)
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument("--lr", type=float, default=1e-3)
    p.add_argument("--weight-decay", type=float, default=1e-2)
    p.add_argument("--top-fraction", type=float, default=0.01)
    p.add_argument("--points-per-tile", type=int, default=10)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--name", default="seghead-dinov2-s14")
    a = p.parse_args()

    out = Path(a.out_dir)
    source = out / "cache" / "features" / a.features
    index = io.read_json(source / "index.json")
    features = np.load(source / "features.f16.npy", mmap_mode="r")
    n_cells, channels = features.shape[1], features.shape[2]
    grid = math.isqrt(n_cells)
    split = current_split(a.splits_dir)
    tiles = {t["tile_id"]: t for t in io.read_csv(out / "tiles.csv")}
    links = defaultdict(list)
    for link in io.read_csv(out / "tile_defects.csv"):
        if group_of(link["label"]) == "corrosion":
            links[link["tile_id"]].append(link)

    ids = index["tile_ids"]
    fold = np.array([split["folds"][tiles[t]["panel_id"]] for t in ids])
    healthy = np.array([tiles[t]["status"] == "healthy" for t in ids])

    # Poids des cases positives : chaque défaut d'une tuile répartit un poids de 1 entre ses cases.
    positive_weight: dict[int, np.ndarray] = {}
    for n, tile_id in enumerate(ids):
        if tile_id in links:
            weight = np.zeros(n_cells, dtype=np.float32)
            for link in links[tile_id]:
                own = np.flatnonzero(positive_cells([link], grid, int(tiles[tile_id]["size"])))
                if len(own):
                    weight[own] = np.maximum(weight[own], 1.0 / len(own))
            if weight.any():
                positive_weight[n] = weight
    print(
        f"{len(positive_weight)} tuiles avec corrosion, {int(healthy.sum())} tuiles saines, "
        f"grille {grid} x {grid}",
        flush=True,
    )

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    rng = np.random.default_rng(a.seed)
    k_top = max(1, round(a.top_fraction * n_cells))

    def load(rows: np.ndarray) -> torch.Tensor:
        """Descripteurs [B, C, G, G] des tuiles demandées."""
        order = np.argsort(rows)  # lecture dans l'ordre du fichier, puis remise en place
        x = np.asarray(features[rows[order]], dtype=np.float32)[np.argsort(order)]
        return torch.from_numpy(x).reshape(len(rows), grid, grid, channels).permute(0, 3, 1, 2)

    scores, points = {}, []
    for k in range(split["n_folds"]):
        start = time.time()
        torch.manual_seed(a.seed + k)
        pos_rows = np.array([n for n in positive_weight if fold[n] != k])
        neg_rows = np.flatnonzero(healthy & (fold != k))
        sample = load(rng.choice(neg_rows, min(256, len(neg_rows)), replace=False))
        mean = sample.mean(dim=(0, 2, 3), keepdim=True).to(device)
        std = sample.std(dim=(0, 2, 3), keepdim=True).clamp(min=1e-6).to(device)

        model = Head(channels, a.hidden, a.dropout).to(device)
        opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.weight_decay)
        half = a.batch_size // 2
        last = math.nan
        for _ in range(a.epochs):
            model.train()
            order = rng.permutation(pos_rows)
            for i in range(0, len(order), half):
                pos = order[i : i + half]
                neg = rng.choice(neg_rows, len(pos), replace=False)
                x = ((load(np.concatenate([pos, neg])).to(device)) - mean) / std
                logits = model(x).reshape(len(pos) + len(neg), n_cells)
                w = torch.from_numpy(np.stack([positive_weight[n] for n in pos])).to(device)
                bce = nn.functional.binary_cross_entropy_with_logits
                loss_pos = (w * bce(logits[: len(pos)], torch.ones_like(w), reduction="none")).sum()
                loss_neg = bce(logits[len(pos) :], torch.zeros_like(logits[len(pos) :]))
                loss = 0.5 * loss_pos / w.sum() + 0.5 * loss_neg
                opt.zero_grad()
                loss.backward()
                opt.step()
                last = float(loss)

        model.eval()
        test = np.flatnonzero(fold == k)
        with torch.no_grad():
            for i in range(0, len(test), 128):
                chunk = test[i : i + 128]
                logits = model((load(chunk).to(device) - mean) / std).reshape(len(chunk), n_cells)
                top = logits.topk(k_top, dim=1).values.mean(dim=1).cpu().tolist()
                strongest = logits.topk(a.points_per_tile, dim=1)
                values, cells = strongest.values.cpu().tolist(), strongest.indices.cpu().tolist()
                for row, n in enumerate(chunk):
                    tile_id = ids[n]
                    scores[tile_id] = round(top[row], 6)
                    cell = int(tiles[tile_id]["size"]) / grid
                    for value, c in zip(values[row], cells[row], strict=True):
                        i_, j_ = divmod(c, grid)
                        points.append(
                            [tile_id, (j_ + 0.5) * cell, (i_ + 0.5) * cell, round(value, 6)]
                        )
        print(
            f"lot {k} : appris sur {len(pos_rows)} tuiles avec corrosion et {len(neg_rows)} "
            f"saines, perte finale {last:.3f}, {len(test)} tuiles notées, "
            f"{time.time() - start:.0f} s",
            flush=True,
        )

    target = out / "predictions" / a.name
    io.write_csv(
        target / "scores.csv", ["tile_id", "score"], [list(s) for s in sorted(scores.items())]
    )
    io.write_csv(target / "points.csv", ["tile_id", "x", "y", "score"], sorted(points))
    params = {
        "features": a.features,
        "model": index["model"],
        "input_size": index["input_size"],
        "head": "conv3x3-conv3x3-conv1x1",
        "hidden": a.hidden,
        "dropout": a.dropout,
        "epochs": a.epochs,
        "batch_size": a.batch_size,
        "lr": a.lr,
        "weight_decay": a.weight_decay,
        "top_fraction": a.top_fraction,
        "points_per_tile": a.points_per_tile,
        "weighting": "defects",
        "training": "cases de corrosion pondérées par défaut ; toutes les cases des tuiles "
        "saines ; reste des tuiles avec défaut ignoré ; autres lots",
    }
    io.write_json(
        target / "declaration.json", make_declaration(a.name, params, a.seed, split["split_id"])
    )
    print(
        f"uv run defects-eval run --scores {target / 'scores.csv'} "
        f"--declaration {target / 'declaration.json'} --points {target / 'points.csv'}"
    )


if __name__ == "__main__":
    main()
