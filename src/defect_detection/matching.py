"""Comparaison de contenu entre images : sont-elles le même scan ?

Un nom de fichier n'identifie pas un scan (voir research.md, R2). On compare donc des
versions réduites, après retrait du profil moyen le long de l'axe de balayage : ce profil
(nervures, bords) est commun à tous les scans d'une même pièce, alors que la texture qui
reste est propre à chaque acquisition.
"""

import hashlib
from pathlib import Path

import numpy as np

from .orientation import OPS, apply_array
from .pixels import open_pixels

THUMB_SHORT = 1024  # côté court visé pour les versions réduites
SHAPE_TOLERANCE = 2  # écart de dimensions toléré entre deux versions réduites


def reduce_mean(pixels: np.ndarray, factor: int) -> np.ndarray:
    """Réduction par moyenne de blocs `factor x factor`, par bandes pour limiter la mémoire."""
    if factor <= 1:
        return np.asarray(pixels, dtype=np.float32)
    h, w = pixels.shape
    hh, ww = h // factor, w // factor
    out = np.empty((hh, ww), dtype=np.float32)
    step = 256
    for i in range(0, hh, step):
        n = min(step, hh - i)
        block = np.asarray(pixels[i * factor : (i + n) * factor, : ww * factor])
        out[i : i + n] = block.reshape(n, factor, ww, factor).mean(axis=(1, 3), dtype=np.float32)
    return out


def thumbnail(
    path: str | Path, cache_dir: str | Path | None = None, thumb_short: int = THUMB_SHORT
) -> np.ndarray:
    """Version réduite d'une image, mise en cache si `cache_dir` est donné."""
    path = Path(path)
    cache = None
    if cache_dir is not None:
        st = path.stat()
        key = f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}|{thumb_short}"
        cache = Path(cache_dir) / (hashlib.sha1(key.encode()).hexdigest() + ".npy")
        if cache.exists():
            return np.load(cache)
    pixels = open_pixels(path)
    factor = max(1, min(pixels.shape) // thumb_short)
    thumb = reduce_mean(pixels, factor)
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        np.save(cache, thumb)
    return thumb


def _residual(a: np.ndarray) -> np.ndarray:
    """Retire le profil médian le long de l'axe long (balayage), puis normalise."""
    axis = 0 if a.shape[0] >= a.shape[1] else 1
    r = a - np.median(a, axis=axis, keepdims=True)
    r = r - r.mean()
    s = float(r.std())
    return r / s if s > 1e-6 else np.zeros_like(r)


def orientation_scores(ref: np.ndarray, img: np.ndarray) -> list[tuple[float, str]]:
    """Score de contenu de `img` contre `ref` pour chaque orientation compatible, décroissant."""
    scores = []
    for op in OPS:
        y = apply_array(img, op)
        if (
            abs(y.shape[0] - ref.shape[0]) > SHAPE_TOLERANCE
            or abs(y.shape[1] - ref.shape[1]) > SHAPE_TOLERANCE
        ):
            continue
        h = min(ref.shape[0], y.shape[0])
        w = min(ref.shape[1], y.shape[1])
        score = float((_residual(ref[:h, :w]) * _residual(np.ascontiguousarray(y[:h, :w]))).mean())
        scores.append((score, op))
    scores.sort(key=lambda t: (-t[0], OPS.index(t[1])))
    return scores


def match(
    ref: np.ndarray, img: np.ndarray, threshold: float, margin: float
) -> tuple[bool, str | None, float]:
    """(même scan ?, orientation amenant `img` sur `ref`, score).

    Même scan seulement si le meilleur score atteint `threshold` et devance le deuxième
    d'au moins `margin` : dans le doute, on sépare.
    """
    scores = orientation_scores(ref, img)
    if not scores:
        return False, None, 0.0
    best, op = scores[0]
    second = scores[1][0] if len(scores) > 1 else -1.0
    ok = best >= threshold and best - second >= margin
    return ok, op, best
