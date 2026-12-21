"""Petit jeu de données synthétique qui reproduit les pièges des vraies données."""

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from defect_detection import pixels

W, H = 128, 320  # un « scan » : côté court W, axe de balayage H
S1, S2, EXP = "20250101", "20250102", "experimentation"


def make_scan(seed: int) -> np.ndarray:
    """Scan texturé : bande noire à gauche (fond), nervures verticales, texture propre au scan."""
    rng = np.random.default_rng(seed)
    noise = np.kron(rng.random((H // 4, W // 4)), np.ones((4, 4)))
    stripes = 0.5 + 0.5 * np.sin(np.arange(W) / 9.0)
    a = 60 + 90 * stripes[None, :] + 70 * noise
    a[:, :32] = 0
    return np.clip(a, 0, 255).astype(np.uint8)


def gamma_rot(a: np.ndarray) -> np.ndarray:
    """Variante gamma, tournée d'un quart de tour horaire, en RVB."""
    g = (255 * (a / 255.0) ** 0.5).astype(np.uint8)
    return np.stack([np.rot90(g, -1)] * 3, axis=-1)


def rot_cw_points(points: list) -> list:
    """Points du repère de base vers le repère tourné d'un quart de tour horaire."""
    return [[H - y, x] for x, y in points]


def save(path: Path, a: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".raw":
        path.write_bytes(a.tobytes())
    elif path.suffix == ".jpg":
        Image.fromarray(a).save(path, quality=95)
    else:
        Image.fromarray(a).save(path)


def annotate(path: Path, image: str, w: int, h: int, shapes: list) -> None:
    data = {
        "version": "3.3.0",
        "imagePath": image,
        "imageWidth": w,
        "imageHeight": h,
        "shapes": [
            {"label": label, "shape_type": kind, "points": pts} for label, kind, pts in shapes
        ],
    }
    path.write_text(json.dumps(data), encoding="utf-8")


RECT = [[40, 100], [60, 100], [60, 130], [40, 130]]
POLY = [[70, 200], [90, 205], [80, 230]]
LINE = [[50, 20], [70, 40], [90, 30]]


@pytest.fixture
def dataset(tmp_path, monkeypatch):
    monkeypatch.setattr(pixels, "RAW_WIDTH", W)
    raw = tmp_path / "raw"

    # C_1 : un seul scan en cinq fichiers, annoté sur la variante gamma tournée.
    c1 = make_scan(1)
    for ext in ("raw", "bmp", "png", "jpg"):
        save(raw / S1 / f"C_1.{ext}", c1)
    save(raw / S1 / "C_1-gamma_2.png", gamma_rot(c1))
    annotate(
        raw / S1 / "C_1-gamma_2.json",
        "C_1-gamma_2.png",
        H,
        W,
        [
            ("corrosion", "rectangle", rot_cw_points(RECT)),
            ("scratch", "polygon", rot_cw_points(POLY)),
        ],
    )

    # C_2 : trois scans différents de la même pièce sous des noms voisins.
    save(raw / S1 / "C_2.raw", make_scan(2))
    save(raw / S1 / "C_2A.jpg", make_scan(3))
    save(raw / S1 / "C_2B.jpg", make_scan(4))
    annotate(raw / S1 / "C_2A.json", "C_2A.jpg", W, H, [("corrosion", "rectangle", RECT)])

    # F_1 : annoté deux fois (jeu pauvre, puis jeu riche sur une copie tournée) + calibration.
    f1 = make_scan(5)
    save(raw / S2 / "F_1.png", f1)
    annotate(raw / S2 / "F_1.json", "F_1.png", W, H, [("corrosion", "rectangle", RECT)])
    save(raw / EXP / "F_1.png", np.rot90(f1, -1))
    annotate(
        raw / EXP / "F_1.json",
        "F_1.png",
        H,
        W,
        [
            ("corrosion", "rectangle", rot_cw_points(RECT)),
            ("pit_corrosion", "polygon", rot_cw_points(POLY)),
            ("scratch", "linestrip", rot_cw_points(LINE)),
        ],
    )
    save(raw / S2 / "F_1_MeasuringTape.jpg", make_scan(6))

    # Autres panneaux, pour le découpage en lots.
    save(raw / S2 / "F_2.png", make_scan(7))
    save(raw / S2 / "F_3.png", make_scan(8))
    annotate(raw / S2 / "F_3.json", "F_3.png", W, H, [("corrosion", "polygon", POLY)])
    save(raw / S2 / "T1_1_Peak.png", make_scan(9))

    # Fichiers à écarter.
    (raw / S2 / "C_9.raw").write_bytes(b"\x00" * 1000)  # tronqué
    (raw / S2 / "notes.txt").write_text("rien")
    save(raw / S2 / "scan.png", make_scan(10))  # nom sans panneau
    annotate(raw / S2 / "orphan.json", "missing.png", W, H, [("corrosion", "rectangle", RECT)])

    return SimpleNamespace(raw=raw, root=tmp_path, c1=c1, f1=f1)


def snapshot(root: Path) -> list:
    """Empreinte d'un dossier : chemins, tailles, dates de modification."""
    return sorted(
        (p.relative_to(root).as_posix(), p.stat().st_size, p.stat().st_mtime_ns)
        for p in root.rglob("*")
        if p.is_file()
    )


# --- Cas d'évaluation en mémoire -----------------------------------------------------

EVAL_SPLIT = {"split_id": "abc123def456", "n_folds": 2, "folds": {"A_1": 0, "B_1": 1, "B_2": 1}}
EVAL_DECLARATION = {
    "split_id": "abc123def456",
    "method": "essai",
    "params": {"k": 1},
    "code_version": "abc1234",
    "seed": 0,
    "cross_validated": True,
}
# défaut -> (classe, tuiles touchées)
EVAL_DEFECTS = {
    "A_1-01-d001": ("corrosion", ["A_1-def-000", "A_1-def-001"]),
    "A_1-01-d002": ("pit_corrosion", ["A_1-def-002"]),
    "A_1-01-d003": ("scratch", ["A_1-def-003"]),
    "B_1-01-d001": ("corrosion", ["B_1-def-000"]),
    "B_1-01-d002": ("dark_spots", ["B_1-def-001"]),
    "B_2-01-d001": ("corrosion", ["B_2-def-000"]),
}


EVAL_ROW = {"healthy": 0, "defective": 2048, "unverified": 4096, "out_of_part": 6144}
# Boîte de chaque défaut dans le repère de son scan. d001 est à cheval sur def-000 et def-001 ;
# les autres sont dans leur tuile, de 100 à 200 px du coin de la tuile.
EVAL_BOXES = {
    "A_1-01-d001": [900, 2100, 1100, 2200],
    "A_1-01-d002": [2148, 2148, 2248, 2248],
    "A_1-01-d003": [3172, 2148, 3272, 2248],
    "B_1-01-d001": [100, 2148, 200, 2248],
    "B_1-01-d002": [1124, 2148, 1224, 2248],
    "B_2-01-d001": [100, 2148, 200, 2248],
    "A_1-02-d001": [100, 2148, 200, 2248],
}


def eval_case(n_healthy: int = 100, extra_scan: int | None = None):
    """Trois panneaux en deux lots : tuiles saines, avec défaut, non vérifiées, hors pièce.

    Un scan par panneau (`<panneau>-01`). Avec `extra_scan=n`, le panneau A_1 reçoit un second
    scan `A_1-02` portant un défaut de corrosion et `n` tuiles saines.
    """
    tiles = []

    def add(panel, scan, prefix, status, short, n):
        # Dans chaque scan : une rangée de tuiles par statut, la tuile i en x = i x 1024.
        tiles.extend(
            {
                "tile_id": f"{prefix}-{short}-{i:03d}",
                "panel_id": panel,
                "acquisition_id": scan,
                "status": status,
                "x": i * 1024,
                "y": EVAL_ROW[status],
                "size": 1024,
            }
            for i in range(n)
        )

    for panel, n_def in (("A_1", 4), ("B_1", 2), ("B_2", 1)):
        for status, short, n in (
            ("healthy", "hea", n_healthy),
            ("defective", "def", n_def),
            ("unverified", "unv", 10),
            ("out_of_part", "out", 5),
        ):
            add(panel, f"{panel}-01", panel, status, short, n)
    defects = dict(EVAL_DEFECTS)
    if extra_scan is not None:
        add("A_1", "A_1-02", "A_1x", "healthy", "hea", extra_scan)
        add("A_1", "A_1-02", "A_1x", "defective", "def", 1)
        defects["A_1-02-d001"] = ("corrosion", ["A_1x-def-000"])
    links = [
        {"tile_id": t, "defect_id": d, "label": label}
        for d, (label, ts) in defects.items()
        for t in ts
    ]
    return tiles, links


def eval_scores(tiles: list, fn) -> list:
    """Lignes de scores : `fn(tuile, rang dans son statut)` -> score."""
    return [{"tile_id": t["tile_id"], "score": str(fn(t, int(t["tile_id"][-3:])))} for t in tiles]


def eval_points(tiles: list, fn) -> list:
    """Lignes de réactions : `fn(tuile, rang)` -> liste de (x, y, score) dans la tuile."""
    return [
        {"tile_id": t["tile_id"], "x": str(x), "y": str(y), "score": str(score)}
        for t in tiles
        for x, y, score in fn(t, int(t["tile_id"][-3:]))
    ]
