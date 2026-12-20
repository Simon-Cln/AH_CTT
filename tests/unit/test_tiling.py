import pytest

from conftest import H, W
from defect_detection.annotations import build_annotations
from defect_detection.catalog import build_catalog
from defect_detection.tiling import (
    LINK_HEADER,
    TILE_HEADER,
    build_tiles,
    grid,
    tile_status,
    touches,
)

SIZE, OVERLAP = 32, 8


def test_grid_covers_everything_and_snaps_to_the_edge():
    assert grid(100, 32, 8) == [0, 24, 48, 68]
    assert grid(64, 32, 0) == [0, 32]
    assert grid(32, 32, 8) == [0]
    for length in (33, 100, 257):
        pos = grid(length, 32, 8)
        assert pos[0] == 0 and pos[-1] == length - 32
        assert all(b - a <= 24 for a, b in zip(pos, pos[1:], strict=False))


def test_grid_refuses_bad_parameters():
    with pytest.raises(ValueError):
        grid(20, 32, 8)
    with pytest.raises(ValueError):
        grid(100, 32, 32)


def test_touches():
    assert touches([30, 30, 40, 40], 0, 0, 32)
    assert touches([30, 30, 40, 40], 32, 32, 32)
    assert not touches([32, 0, 40, 10], 0, 0, 32)  # bord à bord : ne touche pas


def test_status_rule_order():
    assert tile_status(1, 0.0, 0.05, ["non_annotee"]) == "defective"
    assert tile_status(0, 0.01, 0.05, []) == "out_of_part"
    assert tile_status(0, 0.5, 0.05, ["non_annotee"]) == "unverified"
    assert tile_status(0, 0.5, 0.05, ["annotation_incomplete_possible"]) == "unverified"
    assert tile_status(0, 0.5, 0.05, []) == "healthy"


@pytest.fixture
def built(dataset):
    catalog = build_catalog(dataset.raw)
    annotations = build_annotations(dataset.raw, catalog)
    tiles, links = build_tiles(dataset.raw, catalog, annotations, SIZE, OVERLAP)
    return (
        [dict(zip(TILE_HEADER, t, strict=True)) for t in tiles],
        [dict(zip(LINK_HEADER, link, strict=True)) for link in links],
        catalog,
    )


def test_tiles_cover_each_scan_and_skip_calibration(built):
    tiles, _, catalog = built
    scans = [a["acquisition_id"] for a in catalog["acquisitions"] if a["kind"] == "scan"]
    assert {t["acquisition_id"] for t in tiles} == set(scans)
    c1 = [t for t in tiles if t["acquisition_id"] == "C_1-01"]
    assert len(c1) == len(grid(W, SIZE, OVERLAP)) * len(grid(H, SIZE, OVERLAP))
    covered = set()
    for t in c1:
        covered |= {
            (x, y) for x in range(t["x"], t["x"] + SIZE, 8) for y in range(t["y"], t["y"] + SIZE, 8)
        }
    assert covered == {(x, y) for x in range(0, W, 8) for y in range(0, H, 8)}
    assert len({t["tile_id"] for t in tiles}) == len(tiles)


def test_defect_is_linked_to_every_tile_it_touches(built):
    tiles, links, _ = built
    rect = [link for link in links if link["defect_id"] == "C_1-01-d001"]  # bbox 40..60 x 100..130
    by_id = {t["tile_id"]: t for t in tiles}
    expected = {
        t["tile_id"]
        for t in tiles
        if t["acquisition_id"] == "C_1-01" and touches([40, 100, 60, 130], t["x"], t["y"], SIZE)
    }
    assert {link["tile_id"] for link in rect} == expected and len(expected) > 1
    for link in rect:
        t = by_id[link["tile_id"]]
        assert t["status"] == "defective" and "corrosion" in t["labels"].split("|")
        assert 0 <= link["x0"] < link["x1"] <= SIZE and 0 <= link["y0"] < link["y1"] <= SIZE
        assert link["x0"] + t["x"] >= 40 and link["x1"] + t["x"] <= 60


def test_statuses(built):
    tiles, _, catalog = built
    c1 = [t for t in tiles if t["acquisition_id"] == "C_1-01"]
    assert {t["status"] for t in c1} == {"defective", "healthy", "out_of_part"}
    assert all(t["status"] == "out_of_part" for t in c1 if t["x"] == 0)  # bande noire
    unannotated = [t for t in tiles if t["acquisition_id"] == "F_2-01"]
    assert {t["status"] for t in unannotated} == {"unverified", "out_of_part"}
    f1 = next(
        a["acquisition_id"]
        for a in catalog["acquisitions"]
        if a["panel_id"] == "F_1" and a["kind"] == "scan"
    )
    assert "healthy" not in {t["status"] for t in tiles if t["acquisition_id"] == f1}
