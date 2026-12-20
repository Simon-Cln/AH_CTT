import numpy as np

from conftest import make_scan
from defect_detection.baselines import (
    PIXEL_PARAMS,
    code_version,
    dark_spot_score,
    make_declaration,
    pixel_scores,
    random_scores,
)
from defect_detection.catalog import build_catalog
from defect_detection.evaluation import validate_declaration

TILES = [{"tile_id": f"A_1-01-y{i:05d}-x00000"} for i in (3, 1, 2)]


def test_random_scores_are_reproducible_and_cover_every_tile():
    a, b = random_scores(TILES, 7), random_scores(TILES, 7)
    assert a == b and a != random_scores(TILES, 8)
    assert [t for t, _ in a] == sorted(t["tile_id"] for t in TILES)
    assert all(0 <= s < 1 for _, s in a)


def test_dark_spot_score_rises_with_dark_spots():
    rng = np.random.default_rng(0)
    clean = (150 + 4 * rng.standard_normal((128, 128))).clip(0, 255).astype(np.uint8)
    clean[:, 40:60] = 60  # nervure verticale : ne doit pas compter
    spotted = clean.copy()
    spotted[30:46, 80:96] = 40  # tache sombre
    assert dark_spot_score(clean) < 0.002
    assert dark_spot_score(spotted) > dark_spot_score(clean) + 0.01
    assert dark_spot_score(np.zeros((128, 128), dtype=np.uint8)) == 0.0


def test_pixel_scores_use_only_tile_positions(dataset):
    catalog = build_catalog(dataset.raw)
    tiles = [
        {"tile_id": "b", "acquisition_id": "C_1-01", "x": "64", "y": "32", "size": "32"},
        {"tile_id": "a", "acquisition_id": "C_1-01", "x": "0", "y": "0", "size": "32"},
    ]
    scores = pixel_scores(dataset.raw, catalog, tiles)
    assert [t for t, _ in scores] == ["a", "b"]
    assert dict(scores)["a"] == 0.0  # bande noire uniforme
    assert dict(scores)["b"] == round(dark_spot_score(make_scan(1)[32:64, 64:96]), 6)


def test_declaration_is_complete_and_accepted():
    d = make_declaration("pixels", PIXEL_PARAMS, 0, "abc")
    validate_declaration(d, "abc")
    assert d["params"] == {"reduce": 4, "min_drop": 8.0, "sigmas": 4.0}
    assert d["code_version"]


def test_code_version_outside_a_repository(tmp_path):
    assert code_version(tmp_path) == "inconnue"
