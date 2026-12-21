"""Faux détecteur et petit site de test, partagés par les tests de détection et du serveur."""

import numpy as np

from conftest import save
from defect_detection import io
from defect_detection.web_state import AppState

W, H, TILE, OVERLAP, CELL = 96, 160, 32, 8, 8
INFO = {
    "name": "essai",
    "descriptor": {"model": "factice", "input_size": 32, "crops": 1},
    "tile_size": TILE,
    "overlap": OVERLAP,
    "training": {"target": "all", "n_defects": 3, "n_panels": 1, "panels": ["C_1"]},
    "code_version": "abc1234",
    "cross_validation": {"method": "essai-cv", "per_tile": "164 / 206", "localized": "138 / 206"},
}


def describe(arrays: np.ndarray) -> np.ndarray:
    """Descripteur factice : luminosité moyenne et contraste de chaque case de 8 px."""
    b, h, w = arrays.shape
    cells = arrays.reshape(b, h // CELL, CELL, w // CELL, CELL).astype(np.float32) / 255
    mean, std = cells.mean(axis=(2, 4)), cells.std(axis=(2, 4))
    return np.stack([mean, std], axis=-1).reshape(b, -1, 2)


MODEL = {"w": np.array([-1.0, 0.0], dtype=np.float32), "b": 0.0, "info": INFO}  # sombre = suspect


def scan_image() -> np.ndarray:
    """Pièce claire, bande noire hors pièce à gauche, deux taches sombres."""
    a = np.full((H, W), 200, dtype=np.uint8)
    a[:, :32] = 0  # hors pièce
    a[40:48, 48:56] = 40  # tache A : une case, la plus sombre
    a[104:112, 72:88] = 80  # tache B : deux cases
    return a


def make_site(tmp_path, with_model=True):
    raw, processed = tmp_path / "raw", tmp_path / "processed"
    scans = []
    for name, panel in (("C_9.png", "C_9"), ("C_1.png", "C_1")):
        save(raw / name, scan_image())
        scans.append(
            {
                "acquisition_id": f"{panel}-01",
                "panel_id": panel,
                "reference": name,
                "width": W,
                "height": H,
                "kind": "scan",
                "flags": [],
                "images": [],
            }
        )
    io.write_json(processed / "catalog.json", {"acquisitions": scans})
    io.write_json(
        processed / "annotations.json",
        {
            "acquisitions": {
                "C_9-01": {
                    "defects": [
                        {
                            "defect_id": "C_9-01-d001",
                            "shape_type": "rectangle",
                            "label": "corrosion",
                            "bbox": [10, 20, 30, 50],
                            "points": [[10, 20], [30, 20], [30, 50], [10, 50]],
                        }
                    ]
                },
                "C_1-01": {"defects": []},
            },
            "discarded": [],
        },
    )
    model_dir = processed / "models" / "defauts"
    if with_model:
        model_dir.mkdir(parents=True)
        np.savez(model_dir / "model.npz", w=MODEL["w"], b=np.array([0.0], dtype=np.float32))
        io.write_json(model_dir / "model.json", INFO)
    return AppState(raw, processed, model_dir, lambda info: describe), raw, processed
