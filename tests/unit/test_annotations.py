import pytest

from conftest import LINE, POLY, RECT, H, W, annotate
from defect_detection.annotations import build_annotations
from defect_detection.catalog import build_catalog


@pytest.fixture
def result(dataset):
    catalog = build_catalog(dataset.raw)
    return build_annotations(dataset.raw, catalog)["acquisitions"], catalog


def pts(defect):
    return [tuple(p) for p in defect["points"]]


def test_defects_come_back_to_the_reference_frame(result):
    acqs, _ = result
    c1 = acqs["C_1-01"]
    assert c1["main_source"] == "20250101/C_1-gamma_2.json"
    assert c1["flags"] == []
    rect, poly = c1["defects"]
    assert (rect["defect_id"], rect["label"], rect["shape_type"]) == (
        "C_1-01-d001",
        "corrosion",
        "rectangle",
    )
    assert sorted(pts(rect)) == sorted(map(tuple, RECT))
    assert rect["bbox"] == [40, 100, 60, 130]
    assert sorted(pts(poly)) == sorted(map(tuple, POLY))
    assert poly["shape_type"] == "polygon"
    assert not rect["clipped"]


def test_annotations_are_not_carried_to_another_acquisition(result):
    acqs, _ = result
    assert len(acqs["C_2-02"]["defects"]) == 1  # C_2A, annoté
    assert acqs["C_2-01"]["defects"] == [] and acqs["C_2-01"]["flags"] == ["non_annotee"]
    assert acqs["C_2-03"]["defects"] == [] and acqs["C_2-03"]["flags"] == ["non_annotee"]


def test_richest_file_is_the_main_set(result):
    acqs, catalog = result
    f1_id = next(
        a["acquisition_id"]
        for a in catalog["acquisitions"]
        if a["panel_id"] == "F_1" and a["kind"] == "scan"
    )
    f1 = acqs[f1_id]
    assert f1["main_source"] == "experimentation/F_1.json"
    assert f1["secondary_sources"] == [{"path": "20250102/F_1.json", "n_shapes": 1}]
    assert f1["flags"] == ["annotation_incomplete_possible"]
    assert [d["shape_type"] for d in f1["defects"]] == ["rectangle", "polygon", "linestrip"]
    assert sorted(pts(f1["defects"][0])) == sorted(map(tuple, RECT))
    assert sorted(pts(f1["defects"][2])) == sorted(map(tuple, LINE))


def test_calibration_has_no_annotations(result):
    acqs, catalog = result
    calib = next(a for a in catalog["acquisitions"] if a["kind"] == "calibration")
    assert calib["acquisition_id"] not in acqs


def test_orphan_annotation_is_discarded(dataset):
    out = build_annotations(dataset.raw, build_catalog(dataset.raw))
    assert out["discarded"] == [{"path": "20250102/orphan.json", "reason": "image_annotee_absente"}]


def test_identical_copies_do_not_raise_the_flag(dataset):
    annotate(
        dataset.raw / "20250102" / "F_3_copie.json",
        "F_3.png",
        W,
        H,
        [("corrosion", "polygon", POLY)],
    )
    out = build_annotations(dataset.raw, build_catalog(dataset.raw))["acquisitions"]["F_3-01"]
    assert out["flags"] == [] and len(out["secondary_sources"]) == 1


def test_out_of_image_points_are_clipped(dataset):
    annotate(
        dataset.raw / "20250102" / "F_2.json",
        "F_2.png",
        W,
        H,
        [("corrosion", "rectangle", [[100, 300], [150, 340]])],
    )
    d = build_annotations(dataset.raw, build_catalog(dataset.raw))["acquisitions"]["F_2-01"]
    (defect,) = d["defects"]
    assert defect["clipped"] and defect["bbox"] == [100, 300, W, H]
    assert len(defect["points"]) == 4  # rectangle à 2 points développé en 4 coins


def test_wrong_declared_size_is_not_trusted(dataset):
    annotate(dataset.raw / "20250102" / "F_2.json", "F_2.png", W + 1, H, [("x", "polygon", POLY)])
    out = build_annotations(dataset.raw, build_catalog(dataset.raw))
    assert {"path": "20250102/F_2.json", "reason": "repere_a_verifier"} in out["discarded"]
    assert out["acquisitions"]["F_2-01"]["flags"] == ["non_annotee"]
