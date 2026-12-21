"""Outil de détection sur un vrai scan. Demande le modèle final et le groupe `ml`."""

from pathlib import Path

import pytest

from conftest import snapshot
from defect_detection import detect_cli
from defect_detection.io import read_csv, read_json

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
SCAN = RAW / "20251015" / "C_6.raw"  # panneau jamais annoté, absent de l'apprentissage
MODEL = ROOT / "data" / "processed" / "models" / "defauts"

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        not SCAN.exists() or not (MODEL / "model.npz").exists(),
        reason="scan ou modèle final absent (voir quickstart 006)",
    ),
]


def test_real_scan_gives_a_map_a_ranked_list_and_a_summary(tmp_path):
    pytest.importorskip("torch", reason="groupe de dépendances ml absent")
    before = snapshot(RAW)
    args = ["scan", str(SCAN), "--model-dir", str(MODEL), "--raw-dir", str(RAW)]
    assert detect_cli.main([*args, "--out-dir", str(tmp_path / "a")]) == 0
    assert detect_cli.main([*args, "--out-dir", str(tmp_path / "b")]) == 0
    assert snapshot(RAW) == before  # SC-006

    for name in ("zones.csv", "resume.json"):  # SC-003
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    assert (tmp_path / "a" / "carte.jpg").stat().st_size > 0

    summary = read_json(tmp_path / "a" / "resume.json")
    zones = read_csv(tmp_path / "a" / "zones.csv")
    assert summary["n_zones"] == len(zones) > 0
    assert 0 < summary["share_flagged"] <= summary["share_requested"] == 0.01
    assert summary["warnings"] == []  # C_6 n'a pas servi à l'apprentissage
    assert "C_6" not in summary["model"]["training"]["panels"]
    scores = [float(z["score"]) for z in zones]
    assert scores == sorted(scores, reverse=True)
    assert [int(z["rank"]) for z in zones] == list(range(1, len(zones) + 1))
    for z in zones:  # SC-002
        assert 0 <= int(z["x0"]) < int(z["x1"]) <= summary["width"]
        assert 0 <= int(z["y0"]) < int(z["y1"]) <= summary["height"]
        assert float(z["score"]) > summary["threshold"]
