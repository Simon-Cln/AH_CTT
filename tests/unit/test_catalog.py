import pytest

from defect_detection.catalog import build_catalog, panel_id


@pytest.fixture
def catalog(dataset):
    return build_catalog(dataset.raw)


def acq(catalog, acq_id):
    return next(a for a in catalog["acquisitions"] if a["acquisition_id"] == acq_id)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("C_1.raw", "C_1"),
        ("C_1-gamma-2.png", "C_1"),
        ("C_5A-gamma_2.jpg", "C_5"),
        ("F_3B_.png", "F_3"),
        ("C_3__.png", "C_3"),
        ("T1_1_Peak.jpg", "T1_1"),
        ("F_1_MeasuringTape.jpg", "F_1"),
        ("scan.png", None),
    ],
)
def test_panel_id(name, expected):
    assert panel_id(name) == expected


def test_panels(catalog):
    assert [p["panel_id"] for p in catalog["panels"]] == ["C_1", "C_2", "F_1", "F_2", "F_3", "T1_1"]


def test_one_scan_in_five_files_is_one_acquisition(catalog):
    a = acq(catalog, "C_1-01")
    assert [p["panel_id"] for p in catalog["panels"] if "C_1-01" in p["acquisitions"]] == ["C_1"]
    assert len(a["images"]) == 5
    assert a["reference"] == "20250101/C_1.raw"
    assert a["flags"] == []
    by_path = {i["path"]: i for i in a["images"]}
    assert by_path["20250101/C_1.raw"]["orientation"] == "id"
    assert by_path["20250101/C_1-gamma_2.png"]["orientation"] == "rot90ccw"
    assert by_path["20250101/C_1-gamma_2.png"]["gamma"] is True
    assert by_path["20250101/C_1-gamma_2.png"]["match_score"] > 0.98  # gamma annulée
    assert by_path["20250101/C_1.jpg"]["lossless"] is False


def test_same_name_different_scans_are_separate_acquisitions(catalog):
    c2 = [a for a in catalog["acquisitions"] if a["panel_id"] == "C_2"]
    assert [a["reference"] for a in c2] == [
        "20250101/C_2.raw",
        "20250101/C_2A.jpg",
        "20250101/C_2B.jpg",
    ]
    assert all(len(a["images"]) == 1 for a in c2)
    assert c2[0]["flags"] == []
    assert c2[1]["flags"] == ["reference_avec_perte"]


def test_rotated_copy_joins_its_scan_and_calibration_is_apart(catalog):
    f1 = [a for a in catalog["acquisitions"] if a["panel_id"] == "F_1"]
    kinds = {a["reference"]: a["kind"] for a in f1}
    assert kinds == {
        "20250102/F_1.png": "scan",
        "20250102/F_1_MeasuringTape.jpg": "calibration",
    }
    scan = next(a for a in f1 if a["kind"] == "scan")
    rotated = next(i for i in scan["images"] if i["path"] == "experimentation/F_1.png")
    assert rotated["orientation"] == "rot90ccw"


def test_discarded_files_have_a_reason(catalog):
    assert {d["path"]: d["reason"] for d in catalog["discarded"]} == {
        "20250102/C_9.raw": "tronque",
        "20250102/notes.txt": "format_non_gere",
        "20250102/scan.png": "nom_non_reconnu",
    }


def test_every_file_is_accounted_for(catalog, dataset):
    files = {p.relative_to(dataset.raw).as_posix() for p in dataset.raw.rglob("*") if p.is_file()}
    seen = (
        {i["path"] for a in catalog["acquisitions"] for i in a["images"]}
        | set(catalog["annotation_files"])
        | {d["path"] for d in catalog["discarded"]}
    )
    assert seen == files


def test_catalog_is_deterministic(catalog, dataset):
    assert build_catalog(dataset.raw) == catalog
