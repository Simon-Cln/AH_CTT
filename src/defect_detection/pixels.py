"""Accès aux pixels des scans, sans jamais écrire dans les données brutes.

`raw` et `bmp` 8 bits sont lus par projection mémoire (rien n'est chargé d'avance) ;
`png`, `jpg` et `tiff` sont décodés entièrement en niveaux de gris.
"""

import struct
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None  # les scans dépassent la limite de sécurité par défaut de Pillow

RAW_WIDTH = 16384  # largeur des fichiers .raw (octets bruts, sans en-tête)

FORMATS = {
    "raw": "raw",
    "bmp": "bmp",
    "tif": "tiff",
    "tiff": "tiff",
    "png": "png",
    "jpg": "jpg",
    "jpeg": "jpg",
}


class ImageError(Exception):
    """Image inutilisable. `reason` vaut `illisible` ou `tronque`."""

    def __init__(self, reason: str, message: str):
        super().__init__(message)
        self.reason = reason


def image_format(path: str | Path) -> str | None:
    return FORMATS.get(Path(path).suffix.lower().lstrip("."))


def _raw_shape(path: Path) -> tuple[int, int]:
    size = path.stat().st_size
    if size == 0 or size % RAW_WIDTH:
        raise ImageError("tronque", f"{path.name} : taille non multiple de {RAW_WIDTH}")
    return size // RAW_WIDTH, RAW_WIDTH


def _bmp_layout(path: Path) -> tuple[int, int, int, int, bool] | None:
    """(offset, largeur, hauteur, octets par ligne, bas-en-haut) ou None si non projetable."""
    with open(path, "rb") as f:
        head = f.read(54)
    if len(head) < 54 or head[:2] != b"BM":
        raise ImageError("illisible", f"{path.name} : en-tête BMP invalide")
    offset = struct.unpack("<I", head[10:14])[0]
    width, height = struct.unpack("<ii", head[18:26])
    bpp = struct.unpack("<H", head[28:30])[0]
    compression = struct.unpack("<I", head[30:34])[0]
    if bpp != 8 or compression != 0 or width <= 0 or height == 0:
        return None
    row = (width + 3) // 4 * 4
    if path.stat().st_size < offset + row * abs(height):
        raise ImageError("tronque", f"{path.name} : fichier plus court que son en-tête")
    return offset, width, abs(height), row, height > 0


def image_size(path: str | Path) -> tuple[int, int]:
    """(largeur, hauteur) sans décoder l'image."""
    path = Path(path)
    fmt = image_format(path)
    if fmt is None:
        raise ImageError("illisible", f"{path.name} : format non géré")
    if fmt == "raw":
        h, w = _raw_shape(path)
        return w, h
    if fmt == "bmp":
        layout = _bmp_layout(path)
        if layout is not None:
            return layout[1], layout[2]
    try:
        with Image.open(path) as im:
            return im.size
    except Exception as e:  # Pillow lève des types variés selon le format
        raise ImageError("illisible", f"{path.name} : {e}") from e


def open_pixels(path: str | Path) -> np.ndarray:
    """Tableau 2D uint8 (hauteur, largeur) donnant accès aux pixels de l'image."""
    path = Path(path)
    fmt = image_format(path)
    if fmt is None:
        raise ImageError("illisible", f"{path.name} : format non géré")
    if fmt == "raw":
        return np.memmap(path, dtype=np.uint8, mode="r", shape=_raw_shape(path))
    if fmt == "bmp":
        layout = _bmp_layout(path)
        if layout is not None:
            offset, width, height, row, bottom_up = layout
            m = np.memmap(path, dtype=np.uint8, mode="r", offset=offset, shape=(height, row))
            m = m[:, :width]
            return m[::-1] if bottom_up else m
    try:
        with Image.open(path) as im:
            return np.asarray(im.convert("L"))
    except OSError as e:
        reason = "tronque" if "truncated" in str(e).lower() else "illisible"
        raise ImageError(reason, f"{path.name} : {e}") from e
    except Exception as e:
        raise ImageError("illisible", f"{path.name} : {e}") from e


def read_window(pixels: np.ndarray, x: int, y: int, size: int) -> np.ndarray:
    """Copie de la fenêtre `[x, x+size) x [y, y+size)`."""
    h, w = pixels.shape
    if x < 0 or y < 0 or x + size > w or y + size > h:
        raise ValueError(f"fenêtre ({x}, {y}, {size}) hors de l'image {w}x{h}")
    return np.ascontiguousarray(pixels[y : y + size, x : x + size])
