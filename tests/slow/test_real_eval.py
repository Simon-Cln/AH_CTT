"""Protocole d'évaluation sur les vraies données. À lancer après les références du quickstart."""

import math
from collections import Counter
from pathlib import Path

import pytest

from conftest import snapshot
from defect_detection import eval_cli
from defect_detection.evaluation import group_of
from defect_detection.io import read_csv, read_json

ROOT = Path(__file__).resolve().parents[2]
RAW, OUT, SPLITS = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "splits"
SOCLE = ["catalog.json", "annotations.json", "tiles.csv", "tile_defects.csv", "report.md"]


def result_of(method: str) -> dict:
    split_id = read_json(SPLITS / "current.json")["split_id"]
    return read_json(OUT / "evaluations" / f"{method}-{split_id}" / "results.json")


def _ready() -> bool:
    try:
        result_of("random"), result_of("pixels")
    except (OSError, ValueError, KeyError):
        return False
    return RAW.is_dir()


pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(not _ready(), reason="références non évaluées (voir quickstart 002)"),
]


@pytest.mark.parametrize("method", ["random", "pixels"])
def test_effectives_match_the_data_foundation(method):
    result = result_of(method)
    annotations = read_json(OUT / "annotations.json")
    expected = Counter(
        group_of(d["label"]) for a in annotations["acquisitions"].values() for d in a["defects"]
    )
    assert all(f["evaluable"] for f in result["folds"])
    assert {c["group"]: c["n_defects"] for c in result["classes"]} == dict(expected)
    status = Counter(t["status"] for t in read_csv(OUT / "tiles.csv"))
    assert sum(f["n_healthy"] for f in result["folds"]) == status["healthy"]
    assert sum(f["n_defective"] for f in result["folds"]) == status["defective"]
    for f in result["folds"]:
        for p in f["operating_points"]:
            assert p["fa_achieved"] <= p["fa_rate"] + 1e-9


def test_sc006_random_reference_behaves_like_chance():
    result = result_of("random")
    assert all(abs(f["auroc"]["tous"] - 0.5) < 0.1 for f in result["folds"])
    # À 5 % de fausses alarmes, la part de tuiles avec défaut en alarme doit rester à moins
    # de trois écarts-types d'échantillonnage de 5 %.
    split = result["split"]["folds"]
    scores = {r["tile_id"]: float(r["score"]) for r in read_csv(_scores("random"))}
    for f in result["folds"]:
        cut = next(p for p in f["operating_points"] if p["fa_rate"] == 0.05)["threshold"]
        defective = [
            scores[t["tile_id"]]
            for t in read_csv(OUT / "tiles.csv")
            if t["status"] == "defective" and split[t["panel_id"]] == f["fold"]
        ]
        share = sum(s > cut for s in defective) / len(defective)
        assert abs(share - 0.05) < 3 * math.sqrt(0.05 * 0.95 / len(defective)) + 0.01


def _scores(method: str) -> Path:
    return OUT / "predictions" / method / "scores.csv"


def test_sc003_sc008_rerun_is_identical_and_nothing_else_changes(tmp_path):
    raw_before = snapshot(RAW)
    socle_before = {n: (OUT / n).read_bytes() for n in SOCLE}
    splits_before = snapshot(SPLITS)
    for method in ("random", "pixels"):
        pred = OUT / "predictions" / method
        target = OUT / "evaluations" / f"{method}-{result_of(method)['split']['split_id']}"
        before = (target / "results.json").read_bytes()
        args = [
            "--scores",
            str(pred / "scores.csv"),
            "--declaration",
            str(pred / "declaration.json"),
        ]
        assert eval_cli.main(["run", *args]) == 0  # identique : accepté sans --force
        assert (target / "results.json").read_bytes() == before
    assert snapshot(RAW) == raw_before and snapshot(SPLITS) == splits_before
    assert {n: (OUT / n).read_bytes() for n in SOCLE} == socle_before
