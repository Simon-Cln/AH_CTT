import pytest

from defect_detection.annotations import build_annotations
from defect_detection.catalog import build_catalog
from defect_detection.report import build_report, defect_counts
from defect_detection.splits import corrosion_per_panel, make_split
from defect_detection.tiling import TILE_HEADER, build_tiles

PARAMS = {"tile_size": 32, "overlap": 8, "bg_level": 16, "min_fg_fraction": 0.05}


@pytest.fixture
def report(dataset):
    catalog = build_catalog(dataset.raw)
    annotations = build_annotations(dataset.raw, catalog)
    rows, _ = build_tiles(dataset.raw, catalog, annotations, 32, 8)
    tiles = [dict(zip(TILE_HEADER, map(str, r), strict=True)) for r in rows]
    split = make_split(corrosion_per_panel(catalog, annotations), 3)
    return build_report(catalog, annotations, tiles, split, PARAMS), annotations, tiles, split


def rows(text, title):
    """Lignes de données du tableau qui suit le titre donné."""
    section = text.split(f"## {title}")[1].split("\n## ")[0]
    lines = [line for line in section.splitlines() if line.startswith("|")]
    return [[c.strip() for c in line.strip("|").split("|")] for line in lines[2:]]


def test_class_totals_match_the_main_sets(report):
    text, annotations, _, _ = report
    counts = defect_counts(annotations)
    table = {r[0]: int(r[1]) for r in rows(text, "Défauts par classe")}
    assert table == dict(counts) == {"corrosion": 4, "pit_corrosion": 1, "scratch": 2}
    for r in rows(text, "Défauts par classe"):
        assert int(r[1]) == int(r[2]) + int(r[3]) + int(r[4])


def test_panel_and_fold_totals_agree(report):
    text, annotations, tiles, split = report
    total = sum(defect_counts(annotations).values())
    assert sum(int(r[-1]) for r in rows(text, "Défauts par panneau")) == total
    folds = rows(text, "Par lot")
    assert len(folds) == split["n_folds"]
    assert sum(int(r[2]) for r in folds) == total
    assert [int(r[3]) for r in folds] == split["corrosion_per_fold"]
    assert sum(int(c) for r in folds for c in r[4:]) == len(tiles)
    assert sum(int(r[1]) for r in rows(text, "Tuiles par statut")) == len(tiles)


def test_discarded_flags_and_parameters_are_listed(report):
    text, _, _, split = report
    for needle in (
        "`20250102/C_9.raw`",
        "tronque",
        "image_annotee_absente",
        "annotation_incomplete_possible",
        "reference_avec_perte",
        "non_annotee",
        split["split_id"],
        "tile_size",
        "match_threshold",
    ):
        assert needle in text
