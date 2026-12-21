"""État du serveur d'inspection, avec le descripteur factice des tests de détection."""

import base64
import json

import numpy as np
import pytest

from conftest import save, snapshot
from defect_detection import io
from defect_detection.detect import detect_scan, threshold_for_share
from defect_detection.web_state import (
    ModelMissing,
    NotAnalysed,
    NotFound,
    fast_threshold,
)
from fakes import MODEL, H, W, describe, make_site, scan_image


@pytest.fixture
def site(tmp_path):
    return make_site(tmp_path)


def analyse(state, scan_id="C_9-01"):
    assert state.start_analysis(scan_id, batch_size=4) == "en_cours"
    return list(state.job(scan_id).stream())


def test_scans_are_listed_with_their_state(site):
    state, _, _ = site
    scans = {s["id"]: s for s in state.scans()}
    assert set(scans) == {"C_1-01", "C_9-01"}
    assert scans["C_9-01"] == {
        "id": "C_9-01",
        "panel_id": "C_9",
        "name": "C_9.png",
        "width": W,
        "height": H,
        "status": "nouveau",
        "seen_in_training": False,
        "annotated": 1,
    }
    # Les annotations suivent la pièce couchée : (x, y) du scan s'affiche en (y, largeur - x).
    shape = state.annotations("C_9-01")["shapes"][0]
    assert shape["points"][0] == [20, W - 10] and shape["view"] == [20, W - 30, 50, W - 10]
    assert "label" not in shape  # le site ne distingue pas les types
    assert state.annotations("C_1-01") == {"shapes": []}
    assert scans["C_1-01"]["seen_in_training"] is True  # C_1 a servi à l'apprentissage
    with pytest.raises(NotFound):
        state.pyramid("Z_1-01")


def test_analysis_streams_its_progress_and_is_kept(site):
    state, raw, processed = site
    before = snapshot(raw)
    events = analyse(state)
    kinds = [e["type"] for e in events]
    assert kinds[0] == "prepare" and kinds[1] == "start" and kinds[-1] == "done"
    assert set(kinds[2:-1]) == {"batch"} and len(kinds) > 4
    start = events[1]
    # la pièce est affichée couchée : 12 lignes et 20 colonnes de cases
    assert (start["rows"], start["cols"], start["cell"], start["cells"]) == (12, 20, 8, 4)
    done = [e["done"] for e in events if e["type"] == "batch"]
    assert done == sorted(done) and done[-1] <= start["total"]

    # Les lots suffisent à reconstruire la carte conservée.
    rebuilt = np.full((12, 20), -np.inf, dtype=np.float32)
    for e in events:
        if e["type"] != "batch":
            continue
        values = np.frombuffer(base64.b64decode(e["data"]), dtype="<f4")
        offset = 0
        for i, j, h, w in e["tiles"]:
            block = values[offset : offset + h * w].reshape(h, w)
            offset += h * w
            assert i >= 0 and j >= 0 and i + h <= 12 and j + w <= 20
            np.maximum(rebuilt[i : i + h, j : j + w], block, out=rebuilt[i : i + h, j : j + w])
        assert offset == len(values)
    heat, meta, ordered = state.heat("C_9-01")
    assert np.array_equal(rebuilt, np.rot90(heat, 1))
    assert np.array_equal(state.view_heat("C_9-01")[0], np.rot90(heat, 1))
    assert (meta["cell_px"], meta["rows"], meta["cols"], meta["part_cells"]) == (8, 20, 12, 160)
    assert len(ordered) == 160 and ordered[0] >= ordered[-1]
    json.dumps(events)  # tout événement se sérialise

    assert state.status("C_9-01") == "analyse"
    assert state.start_analysis("C_9-01") == "analyse"  # pas de second calcul
    assert snapshot(raw) == before
    assert (processed / "web" / "analyses" / "C_9-01" / "heat.npy").exists()


def test_result_matches_the_command(site, tmp_path):
    state, raw, _ = site
    analyse(state)
    for share, merge, small in ((0.02, 0, 1), (0.02, 128, 2), (0.01, 0, 1), (1.0, 16, 1)):
        result = state.result("C_9-01", share, merge, small)
        expected = detect_scan(
            raw / "C_9.png",
            MODEL,
            describe,
            share,
            tmp_path / "cli",
            merge_distance=merge,
            min_cells=small,
        )
        zones = io.read_csv(tmp_path / "cli" / "zones.csv")
        assert (
            [{k: str(z[k]) for k in zones[0]} for z in result["zones"]] == zones if zones else True
        )
        for key in ("share_flagged", "threshold", "flagged_cells", "part_cells", "n_zones"):
            assert result[key] == expected[key], key
        assert result["n_zones_dropped"] == expected["n_zones_dropped"]
    first = state.result("C_9-01", 0.02, 0, 1)["zones"][0]
    assert [first[k] for k in ("x0", "y0", "x1", "y1")] == [48, 40, 56, 48]
    assert first["view"] == [40, 40, 48, 48]  # même zone, pièce couchée
    assert state.result("C_9-01", 0.001)["zones"] == []
    assert state.result("C_9-01", 1.0)["everything"] is True


def test_warning_for_a_panel_seen_in_training_and_reading_notes(site):
    state, _, _ = site
    analyse(state, "C_1-01")
    result = state.result("C_1-01", 0.02)
    assert any("C_1 a servi" in w for w in result["warnings"])
    assert any("pas des défauts certifiés" in line for line in result["reading"])
    assert any("164 / 206" in line for line in result["reading"])
    analyse(state)
    assert state.result("C_9-01", 0.02)["warnings"] == []


@pytest.mark.parametrize(
    ("share", "merge", "small"), [(0, 0, 1), (1.5, 0, 1), (0.1, -1, 1), (0.1, 0, 0), (True, 0, 1)]
)
def test_invalid_settings_are_refused(site, share, merge, small):
    state, _, _ = site
    analyse(state)
    with pytest.raises(ValueError):
        state.result("C_9-01", share, merge, small)


def test_missing_analysis_and_missing_model(site, tmp_path):
    state, _, _ = site
    with pytest.raises(NotAnalysed):
        state.heat("C_9-01")
    bare, _, _ = make_site(tmp_path / "sans-modele", with_model=False)
    assert bare.model_info() is None and bare.scans()[0]["seen_in_training"] is False
    with pytest.raises(ModelMissing, match="probe_dino"):
        bare.start_analysis("C_9-01")


def test_failed_analysis_is_reported_and_can_be_retried(site):
    state, raw, _ = site
    (raw / "C_9.png").write_bytes(b"pas une image")
    events = analyse(state)
    assert events[-1]["type"] == "error" and state.status("C_9-01") == "nouveau"
    save(raw / "C_9.png", scan_image())
    assert analyse(state)[-1]["type"] == "done"


def test_fast_threshold_matches_the_reference():
    rng = np.random.default_rng(0)
    heat = np.round(rng.random((30, 40)), 2)  # beaucoup d'ex æquo
    heat[rng.random(heat.shape) < 0.2] = -np.inf
    ordered = np.sort(heat[np.isfinite(heat)])[::-1]
    for share in (0.0005, 0.01, 0.037, 0.25, 0.5, 0.999, 1.0):
        assert fast_threshold(ordered, share) == threshold_for_share(heat, share)
    assert fast_threshold(np.array([]), 0.5) == (None, 0)
