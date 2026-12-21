"""Outils communs aux expériences : lecture des tuiles par lots, descripteurs DINOv2."""

import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import timm
import torch
import torch.nn.functional as F  # noqa: N812

from defect_detection.pixels import open_pixels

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
