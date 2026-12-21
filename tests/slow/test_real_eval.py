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
    measured = Counter({c["group"]: c["n_defects"] for c in result["classes"]})
    excluded = Counter(result["excluded"]["n_defects"])
    total = measured.pop("tous") + excluded.pop("tous")
    assert measured + excluded == expected  # SC-003 de 003 : rien n'est perdu en silence
    assert total == sum(expected.values())  # 005 : le groupe « tous » est la somme des types
    assert result["protocol"]["main_group"] == "tous"
    assert result["main"][0]["n_defects"] + result["main"][0]["n_excluded"] == total
    assert sum(e["n_defects"] for e in result["excluded"]["scans"]) == sum(excluded.values())
    status = Counter(t["status"] for t in read_csv(OUT / "tiles.csv"))
    assert sum(s["n_healthy"] for s in result["scans"]) == status["healthy"]
    assert sum(s["n_defective"] for s in result["scans"]) == status["defective"]
    for unit in [*result["folds"], *(s for s in result["scans"] if s["measurable"])]:
        for p in unit["operating_points"]:
            assert p["fa_achieved"] <= p["fa_rate"] + 1e-9


def test_sc006_random_reference_behaves_like_chance():
    result = result_of("random")
    measurable = [s for s in result["scans"] if s["measurable"] and s["n_defective"] >= 20]
    assert measurable
    scores = {r["tile_id"]: float(r["score"]) for r in read_csv(_scores("random"))}
    tiles = read_csv(OUT / "tiles.csv")
    for s in measurable:
        assert abs(s["auroc"]["tous"] - 0.5) < 0.15
        # À 5 % de fausses alarmes, la part de tuiles avec défaut en alarme doit rester à moins
        # de trois écarts-types d'échantillonnage de 5 %.
        cut = next(p for p in s["operating_points"] if p["fa_rate"] == 0.05)["threshold"]
        defective = [
            scores[t["tile_id"]]
            for t in tiles
            if t["status"] == "defective" and t["acquisition_id"] == s["acquisition_id"]
        ]
        share = sum(v > cut for v in defective) / len(defective)
        assert abs(share - 0.05) < 3 * math.sqrt(0.05 * 0.95 / len(defective)) + 0.01


def _scores(method: str) -> Path:
    return OUT / "predictions" / method / "scores.csv"


def test_sc003_sc008_rerun_is_identical_and_nothing_else_changes(tmp_path):
    raw_before = snapshot(RAW)
    socle_before = {n: (OUT / n).read_bytes() for n in SOCLE}
    splits_before = snapshot(SPLITS)
    for method in ("random", "pixels", "knn-dinov2-s14", "probe-dinov2-s14"):
        pred = OUT / "predictions" / method
        target = OUT / "evaluations" / f"{method}-{result_of(method)['split']['split_id']}"
        before = (target / "results.json").read_bytes()
        args = [
            "--scores",
            str(pred / "scores.csv"),
            "--declaration",
            str(pred / "declaration.json"),
        ]
        if (pred / "points.csv").exists():  # mesure localisée : mêmes entrées qu'à l'origine
            args += ["--points", str(pred / "points.csv")]
        assert eval_cli.main(["run", *args]) == 0  # identique : accepté sans --force
        assert (target / "results.json").read_bytes() == before
    assert snapshot(RAW) == raw_before and snapshot(SPLITS) == splits_before
    assert {n: (OUT / n).read_bytes() for n in SOCLE} == socle_before


def test_localized_measure_covers_the_same_defects_and_scans():
    result = result_of("probe-dinov2-s14")
    local = result["localized"]
    assert local is not None and local["n_points"] > 100_000
    assert [(c["group"], c["n_defects"]) for c in local["classes"]] == [
        (c["group"], c["n_defects"]) for c in result["classes"]
    ]
    measurable = [s["acquisition_id"] for s in result["scans"] if s["measurable"]]
    assert [s["acquisition_id"] for s in local["scans"]] == measurable
    for s in local["scans"]:
        for p in s["operating_points"]:
            assert p["fa_achieved"] <= p["fa_rate"] + 1e-9
    for m in local["main"]:
        assert 0 < m["found"] <= m["n_defects"]
