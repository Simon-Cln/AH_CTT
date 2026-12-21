"""Niveaux de zoom d'un scan et découpage en morceaux d'image pour l'affichage.

Le niveau `k` est le scan réduit d'un facteur `2^k` par moyennes successives. Les niveaux
réduits sont écrits une fois dans un dossier de cache ; le niveau 0 est le scan lui-même, lu par
fenêtres. Rien n'est écrit dans les données brutes.
"""

import io as _io
import math
import threading
from pathlib import Path

import numpy as np
from PIL import Image

from .pixels import open_pixels

TILE = 512  # côté d'un morceau d'image, en pixels
MIN_SIDE = 512  # on arrête de réduire quand le petit côté passe sous cette taille
JPEG_QUALITY = 85


def halve(pixels: np.ndarray, out: np.ndarray, rows_per_step: int = 2048) -> None:
    """Écrit dans `out` l'image réduite de moitié par moyenne de blocs 2 x 2, par bandes."""
    hh, ww = out.shape
    for i in range(0, hh, rows_per_step):
        n = min(rows_per_step, hh - i)
        block = np.asarray(pixels[2 * i : 2 * (i + n), : 2 * ww], dtype=np.uint16)
        out[i : i + n] = (block.reshape(n, 2, ww, 2).sum(axis=(1, 3)) + 2) // 4


def n_levels(width: int, height: int) -> int:
    """Nombre de niveaux réduits à construire (le niveau 0 non compris)."""
    k = 0
    while min(width >> (k + 1), height >> (k + 1)) >= MIN_SIDE:
        k += 1
    return k


def view_box(box: list, scan_width: int, rotated: bool) -> list:
    """Boîte `[x0, y0, x1, y1]` du repère du scan vers le repère d'affichage."""
    x0, y0, x1, y1 = box
    return [y0, scan_width - x1, y1, scan_width - x0] if rotated else [x0, y0, x1, y1]


def view_array(a: np.ndarray, rotated: bool) -> np.ndarray:
    """Tableau du repère du scan vers le repère d'affichage (quart de tour si `rotated`)."""
    return np.rot90(a, 1) if rotated else a


def view_block(i: int, j: int, values: np.ndarray, cols: int, rotated: bool):
    """Bloc de cases `(ligne, colonne, valeurs)` vers le repère d'affichage."""
    if not rotated:
        return i, j, values
    return cols - (j + values.shape[1]), i, np.rot90(values, 1)


class Pyramid:
    """Accès aux morceaux d'image d'un scan, à tous les niveaux de zoom.

    `coarse`, s'il est donné, est une version déjà réduite du scan (d'un facteur
    `coarse_factor`, puissance de 2). Elle sert les vues d'ensemble tant que les niveaux ne sont
    pas construits, pour que la pièce s'affiche sans attendre la lecture du scan.
    """

    def __init__(
        self,
        path: str | Path,
        cache_dir: str | Path,
        width: int,
        height: int,
        coarse: np.ndarray | None = None,
        coarse_factor: int = 1,
    ):
        self.path, self.cache_dir = Path(path), Path(cache_dir)
        self.width, self.height = width, height
        self.n_reduced = n_levels(width, height)
        self.max_level = max(0, math.ceil(math.log2(max(width, height))))
        self.rotated = (
            height > width
        )  # la pièce est affichée couchée : son grand axe à l'horizontale
        self._coarse = None if coarse is None else np.clip(np.rint(coarse), 0, 255).astype(np.uint8)
        self._coarse_k = int(math.log2(coarse_factor)) if coarse is not None else None
        self._levels: list[np.ndarray] = []
        self._lock = threading.Lock()

    def _level(self, k: int) -> np.ndarray:
        """Niveau `k`, construit et mis en cache au besoin (ainsi que ceux qui le précèdent)."""
        with self._lock:
            if not self._levels:
                self._levels.append(open_pixels(self.path))
            while len(self._levels) <= k:
                j = len(self._levels)
                target = self.cache_dir / f"L{j}.npy"
                if not target.exists():
                    self.cache_dir.mkdir(parents=True, exist_ok=True)
                    prev = self._levels[j - 1]
                    partial = target.with_suffix(".partiel.npy")
                    out = np.lib.format.open_memmap(
                        partial,
                        mode="w+",
                        dtype=np.uint8,
                        shape=(prev.shape[0] // 2, prev.shape[1] // 2),
                    )
                    halve(prev, out)
                    out.flush()
                    del out
                    partial.rename(target)  # jamais de niveau à moitié écrit sous son vrai nom
                self._levels.append(np.load(target, mmap_mode="r"))
            return self._levels[k]

    def build(self) -> None:
        """Construit tous les niveaux réduits (appelé en tâche de fond à l'ouverture)."""
        self._level(self.n_reduced)

    @property
    def built(self) -> bool:
        return len(self._levels) > self.n_reduced

    def describe(self) -> dict:
        """Dimensions dans le repère d'affichage, et celles du scan."""
        return {
            "width": self.height if self.rotated else self.width,
            "height": self.width if self.rotated else self.height,
            "scan_width": self.width,
            "scan_height": self.height,
            "rotated": self.rotated,
            "tile_size": TILE,
            "max_level": self.max_level,
            "min_level": max(0, self.max_level - self.n_reduced - 3),
        }

    def overview(self, max_side: int = 1600) -> bytes:
        """La pièce entière, réduite, en JPEG (repère d'affichage)."""
        if self._coarse is not None and not self.built:
            base = self._coarse
        else:
            base = np.asarray(self._level(self.n_reduced))
        base = view_array(base, self.rotated)
        step = max(1, math.ceil(max(base.shape) / max_side))
        if step > 1:
            h, w = base.shape[0] // step, base.shape[1] // step
            base = base[: h * step, : w * step].reshape(h, step, w, step).mean(axis=(1, 3))
        buffer = _io.BytesIO()
        Image.fromarray(np.ascontiguousarray(base).astype(np.uint8)).save(
            buffer, format="JPEG", quality=JPEG_QUALITY
        )
        return buffer.getvalue()

    def region(self, level: int, col: int, row: int) -> np.ndarray | None:
        """Pixels du morceau `(col, row)` au niveau d'affichage `level`, ou None s'il n'existe pas.

        Le niveau d'affichage suit la convention des images à zoom profond : `max_level` est
        le scan entier, chaque niveau inférieur le réduit de moitié.
        """
        k = self.max_level - level
        if k < 0 or level < 0 or col < 0 or row < 0:
            return None
        source_k = min(k, self.n_reduced)
        if self._coarse is not None and k >= self._coarse_k and not self.built:
            base, source_k = self._coarse, self._coarse_k  # vue d'ensemble immédiate
        else:
            base = self._level(source_k)
        base = view_array(base, self.rotated)
        extra = 1 << (k - source_k)  # réduction restante, sur un petit tableau
        x0, y0 = col * TILE * extra, row * TILE * extra
        if x0 >= base.shape[1] or y0 >= base.shape[0]:
            return None
        part = np.asarray(base[y0 : y0 + TILE * extra, x0 : x0 + TILE * extra])
        if extra > 1:
            h, w = part.shape[0] // extra, part.shape[1] // extra
            if h == 0 or w == 0:
                return None
            part = part[: h * extra, : w * extra].reshape(h, extra, w, extra).mean(axis=(1, 3))
        return part.astype(np.uint8)

    def crop(self, box: list, side: int = 240) -> bytes | None:
        """Extrait `[x0, y0, x1, y1]` (repère d'affichage) en JPEG d'au plus `side` px de côté.

        Lu dans le niveau réduit le plus proche de la taille demandée : un extrait de grande
        zone ne lit pas le scan entier.
        """
        shown_w = self.height if self.rotated else self.width
        shown_h = self.width if self.rotated else self.height
        x0, y0 = max(0, int(box[0])), max(0, int(box[1]))
        x1, y1 = min(shown_w, int(box[2])), min(shown_h, int(box[3]))
        if x1 <= x0 or y1 <= y0 or side < 1:
            return None
        k = min(self.n_reduced, max(0, int(math.log2(max(1.0, max(x1 - x0, y1 - y0) / side)))))
        base = view_array(self._level(k), self.rotated)
        part = np.asarray(
            base[y0 >> k : max((y0 >> k) + 1, y1 >> k), x0 >> k : max((x0 >> k) + 1, x1 >> k)]
        )
        image = Image.fromarray(np.ascontiguousarray(part).astype(np.uint8))
        image.thumbnail((side, side))
        buffer = _io.BytesIO()
        image.save(buffer, format="JPEG", quality=JPEG_QUALITY)
        return buffer.getvalue()

    def tile(self, level: int, col: int, row: int) -> bytes | None:
        """Le morceau en JPEG, ou None."""
        part = self.region(level, col, row)
        if part is None:
            return None
        buffer = _io.BytesIO()
        Image.fromarray(part).save(buffer, format="JPEG", quality=JPEG_QUALITY)
        return buffer.getvalue()
