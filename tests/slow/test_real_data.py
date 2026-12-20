"""Invariants sur les vraies données. À lancer après `uv run defects-data all`."""

from collections import Counter
from pathlib import Path

import pytest

from conftest import snapshot
from defect_detection.cli import main
from defect_detection.io import read_csv, read_json
from defect_detection.report import defect_counts

ROOT = Path(__file__).resolve().parents[2]
RAW, OUT, SPLITS = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "splits"
PRODUCTS = ["catalog.json", "annotations.json", "tiles.csv", "tile_defects.csv", "report.md"]

pytestmark = [
    pytest.mark.slow,
    pytest.mark.skipif(
        not RAW.is_dir() or not (OUT / "report.md").exists(),
        reason="données brutes absentes ou préparation non lancée (uv run defects-data all)",
    ),
]


@pytest.fixture(scope="module")
def catalog():
    return read_json(OUT / "catalog.json")


@pytest.fixture(scope="module")
def annotations():
    return read_json(OUT / "annotations.json")


@pytest.fixture(scope="module")
def tiles():
    return read_csv(OUT / "tiles.csv")


def test_sc001_every_raw_file_is_attached_or_discarded(catalog):
    files = {p.relative_to(RAW).as_posix() for p in RAW.rglob("*") if p.is_file()}
    seen = Counter(
        [i["path"] for a in catalog["acquisitions"] for i in a["images"]]
        + catalog["annotation_files"]
        + [d["path"] for d in catalog["discarded"]]
    )
    assert set(seen) == files
    assert all(n == 1 for n in seen.values())
    assert all(d["reason"] for d in catalog["discarded"])


def test_annotation_files_are_all_used_or_discarded(catalog, annotations):
    used = set()
    for a in annotations["acquisitions"].values():
        if a["main_source"]:
            used.add(a["main_source"])
        used |= {s["path"] for s in a["secondary_sources"]}
    used |= {d["path"] for d in annotations["discarded"]}
    assert used == set(catalog["annotation_files"])


def test_sc003_report_totals_match_main_sets(annotations):
    counts = defect_counts(annotations)
    report = (OUT / "report.md").read_text(encoding="utf-8")
    section = report.split("## Défauts par classe")[1].split("\n## ")[0]
    rows = [line.strip("|").split("|") for line in section.splitlines() if line.startswith("|")][2:]
    assert {r[0].strip(): int(r[1]) for r in rows} == dict(counts)
    assert sum(counts.values()) > 0


def test_defects_lie_inside_their_reference_image(catalog, annotations):
    size = {a["acquisition_id"]: (a["width"], a["height"]) for a in catalog["acquisitions"]}
    for acq_id, a in annotations["acquisitions"].items():
        w, h = size[acq_id]
        for d in a["defects"]:
            x0, y0, x1, y1 = d["bbox"]
            assert 0 <= x0 <= x1 <= w and 0 <= y0 <= y1 <= h, d["defect_id"]


def test_sc004_no_panel_in_two_folds(catalog, tiles):
    split = read_json(SPLITS / f"split-{read_json(SPLITS / 'current.json')['split_id']}.json")
    panels = {p["panel_id"] for p in catalog["panels"]}
    assert set(split["folds"]) == panels
    fold_of_tile = {(t["panel_id"], split["folds"][t["panel_id"]]) for t in tiles}
    assert len(fold_of_tile) == len({t["panel_id"] for t in tiles})


def test_every_defect_is_in_at_least_one_tile(annotations):
    linked = {link["defect_id"] for link in read_csv(OUT / "tile_defects.csv")}
    every = {d["defect_id"] for a in annotations["acquisitions"].values() for d in a["defects"]}
    assert every == linked


def test_sc005_sc007_second_run_is_identical_and_raw_is_untouched(tmp_path):
    before = snapshot(RAW)
    out = tmp_path / "processed"
    out.mkdir()
    (out / "cache").symlink_to(OUT / "cache")  # réutilise les versions réduites
    args = ["--raw-dir", str(RAW), "--out-dir", str(out), "--splits-dir", str(tmp_path / "splits")]
    assert main(["all", *args]) == 0
    for name in PRODUCTS:
        assert (out / name).read_bytes() == (OUT / name).read_bytes(), name
    current = read_json(SPLITS / "current.json")["split_id"]
    assert read_json(tmp_path / "splits" / "current.json")["split_id"] == current
    assert snapshot(RAW) == before
