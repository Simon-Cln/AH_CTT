"""Toutes les étapes, par la commande, sur le jeu synthétique."""

import pytest

from conftest import snapshot
from defect_detection.cli import main
from defect_detection.io import read_csv, read_json

PRODUCTS = ["catalog.json", "annotations.json", "tiles.csv", "tile_defects.csv", "report.md"]


@pytest.fixture
def args(dataset):
    root = dataset.root
    return [
        "--raw-dir",
        str(dataset.raw),
        "--out-dir",
        str(root / "processed"),
        "--splits-dir",
        str(root / "splits"),
        "--tile-size",
        "32",
        "--overlap",
        "8",
        "--folds",
        "3",
    ]


def test_all_steps_are_reproducible_and_leave_raw_untouched(dataset, args, capsys):
    out, splits = dataset.root / "processed", dataset.root / "splits"
    before = snapshot(dataset.raw)

    assert main(["all", *args]) == 0
    first = {name: (out / name).read_bytes() for name in PRODUCTS}
    split_files = sorted(p.name for p in splits.glob("split-*.json"))
    assert len(split_files) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert [line.split(" :")[0] for line in lines] == [
        "catalog",
        "annotations",
        "tiles",
        "split",
        "report",
    ]

    assert main(["all", *args]) == 0
    assert {name: (out / name).read_bytes() for name in PRODUCTS} == first
    assert sorted(p.name for p in splits.glob("split-*.json")) == split_files
    assert snapshot(dataset.raw) == before


def test_no_panel_in_two_folds_and_tiles_inherit_their_panel(dataset, args):
    assert main(["all", *args]) == 0
    out, splits = dataset.root / "processed", dataset.root / "splits"
    split = read_json(splits / f"split-{read_json(splits / 'current.json')['split_id']}.json")
    panels = {p["panel_id"] for p in read_json(out / "catalog.json")["panels"]}
    assert set(split["folds"]) == panels
    assert {t["panel_id"] for t in read_csv(out / "tiles.csv")} == panels


def test_steps_can_run_alone_in_order(dataset, args):
    for step in ("catalog", "annotations", "tiles", "split", "report"):
        assert main([step, *args]) == 0
    assert (dataset.root / "processed" / "report.md").exists()


def test_missing_prerequisite_exits_2(dataset, args, capsys):
    assert main(["tiles", *args]) == 2
    assert "catalog" in capsys.readouterr().err


def test_new_split_keeps_the_old_one(dataset, args):
    assert main(["all", *args]) == 0
    assert main(["split", *args[:-1], "4"]) == 0
    assert len(list((dataset.root / "splits").glob("split-*.json"))) == 2
    assert main(["split", *args[:-1], "7"]) == 2  # 6 panneaux seulement


def test_output_inside_raw_exits_2_and_writes_nothing(dataset, capsys):
    before = snapshot(dataset.raw)
    code = main(["all", "--raw-dir", str(dataset.raw), "--out-dir", str(dataset.raw / "processed")])
    assert code == 2 and snapshot(dataset.raw) == before
    assert "données brutes" in capsys.readouterr().err


def test_tile_larger_than_image_exits_2(dataset, args):
    assert main(["catalog", *args]) == 0 and main(["annotations", *args]) == 0
    assert main(["tiles", *args[:6], "--tile-size", "4096"]) == 2


def test_preview_writes_thumbnails(dataset, args):
    assert main(["catalog", *args]) == 0 and main(["annotations", *args]) == 0
    assert main(["preview", *args, "--acquisition", "C_1-01"]) == 0
    files = sorted((dataset.root / "processed" / "preview" / "C_1-01").glob("*.png"))
    assert [f.name for f in files] == ["C_1-01-d001_corrosion.png", "C_1-01-d002_scratch.png"]
    assert main(["preview", *args, "--acquisition", "inconnue"]) == 2
