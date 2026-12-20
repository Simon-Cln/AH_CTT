"""Les 8 orientations d'une image (rotations et retournements), sur tableaux et sur points.

Une orientation `op` attachée à une image est la transformation qui amène cette image
dans le repère de son image de référence : `reference ≈ apply_array(image, op)`.

Coordonnées continues : origine en haut à gauche, l'image couvre `[0, w] x [0, h]`.
"""

from collections.abc import Iterable

import numpy as np

OPS = (
    "id",
    "rot90cw",
    "rot180",
    "rot90ccw",
    "flip_h",
    "flip_v",
    "transpose",
    "antitranspose",
)

_SWAPS_AXES = {"rot90cw", "rot90ccw", "transpose", "antitranspose"}


def apply_array(a: np.ndarray, op: str) -> np.ndarray:
    """Applique l'orientation à un tableau 2D (vue, sans copie)."""
    if op == "id":
        return a
    if op == "rot90cw":
        return np.rot90(a, -1)
    if op == "rot180":
        return np.rot90(a, 2)
    if op == "rot90ccw":
        return np.rot90(a, 1)
    if op == "flip_h":
        return a[:, ::-1]
    if op == "flip_v":
        return a[::-1]
    if op == "transpose":
        return a.T
    if op == "antitranspose":
        return np.rot90(a, 2).T
    raise ValueError(f"orientation inconnue : {op}")


def out_size(op: str, w: int, h: int) -> tuple[int, int]:
    """Dimensions (largeur, hauteur) après orientation d'une image `w x h`."""
    if op not in OPS:
        raise ValueError(f"orientation inconnue : {op}")
    return (h, w) if op in _SWAPS_AXES else (w, h)


def apply_points(
    points: Iterable[tuple[float, float]], op: str, w: int, h: int
) -> list[tuple[float, float]]:
    """Transforme des points d'une image `w x h` vers le repère orienté."""
    if op == "id":
        f = lambda x, y: (x, y)  # noqa: E731
    elif op == "rot90cw":
        f = lambda x, y: (h - y, x)  # noqa: E731
    elif op == "rot180":
        f = lambda x, y: (w - x, h - y)  # noqa: E731
    elif op == "rot90ccw":
        f = lambda x, y: (y, w - x)  # noqa: E731
    elif op == "flip_h":
        f = lambda x, y: (w - x, y)  # noqa: E731
    elif op == "flip_v":
        f = lambda x, y: (x, h - y)  # noqa: E731
    elif op == "transpose":
        f = lambda x, y: (y, x)  # noqa: E731
    elif op == "antitranspose":
        f = lambda x, y: (h - y, w - x)  # noqa: E731
    else:
        raise ValueError(f"orientation inconnue : {op}")
    return [f(float(x), float(y)) for x, y in points]
