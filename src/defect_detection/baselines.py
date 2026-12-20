"""Références sans apprentissage : scores au hasard, et « part de taches sombres » des pixels."""

import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np

from .matching import reduce_mean
from .pixels import open_pixels

REDUCE = 4  # réduction de la tuile avant calcul
MIN_DROP = 8.0  # écart minimal (niveaux de gris) pour qu'un pixel compte comme sombre
SIGMAS = 4.0  # ... ou ce nombre d'écarts robustes, si c'est plus grand
PIXEL_PARAMS = {"reduce": REDUCE, "min_drop": MIN_DROP, "sigmas": SIGMAS}


def code_version(cwd: str | Path = ".") -> str:
    """Commit git courant, suivi de `-modifie` si l'arbre de travail a changé."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        commit = git("rev-parse", "--short", "HEAD")
        return commit + ("-modifie" if git("status", "--porcelain") else "")
    except (OSError, subprocess.CalledProcessError):
        return "inconnue"


def make_declaration(method: str, params: dict, seed: int, split_id: str) -> dict:
    return {
        "split_id": split_id,
        "method": method,
        "params": params,
        "code_version": code_version(),
        "seed": seed,
        "cross_validated": True,  # aucune tuile ne sert à régler une référence
    }


def random_scores(tiles: list[dict], seed: int) -> list[tuple[str, float]]:
    """Un score uniforme par tuile, dans l'ordre des identifiants."""
    ids = sorted(t["tile_id"] for t in tiles)
    values = np.random.default_rng(seed).random(len(ids))
    return [(i, round(float(v), 6)) for i, v in zip(ids, values, strict=True)]


def dark_spot_score(tile: np.ndarray) -> float:
    """Part de pixels nettement plus sombres que leur colonne (les nervures sont verticales)."""
    t = reduce_mean(tile, REDUCE if min(tile.shape) >= 16 * REDUCE else 1)
    r = t - np.median(t, axis=0, keepdims=True)
    sigma = 1.4826 * float(np.median(np.abs(r - np.median(r))))
    return float((r < -max(MIN_DROP, SIGMAS * sigma)).mean())


def pixel_scores(raw_dir: str | Path, catalog: dict, tiles: list[dict]) -> list[tuple[str, float]]:
    """Score « taches sombres » de chaque tuile. N'utilise que la position des tuiles."""
    reference = {a["acquisition_id"]: a["reference"] for a in catalog["acquisitions"]}
    rows: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for t in tiles:
        rows[t["acquisition_id"]][int(t["y"])].append(t)
    out = []
    for acq_id in sorted(rows):
        pixels = open_pixels(Path(raw_dir) / reference[acq_id])
        for y in sorted(rows[acq_id]):
            size = int(rows[acq_id][y][0]["size"])
            band = np.asarray(pixels[y : y + size])  # une bande à la fois en mémoire
            for t in rows[acq_id][y]:
                x = int(t["x"])
                out.append((t["tile_id"], round(dark_spot_score(band[:, x : x + size]), 6)))
    return sorted(out)
