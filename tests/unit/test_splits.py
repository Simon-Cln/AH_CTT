import pytest

from defect_detection.io import UsageError, read_json
from defect_detection.splits import current_split, make_split, write_split

CORROSION = {"C_1": 30, "C_2": 0, "C_3": 12, "F_1": 51, "F_2": 35, "F_3": 0, "T1_1": 4}


def test_each_panel_in_exactly_one_fold():
    s = make_split(CORROSION, 3)
    assert set(s["folds"]) == set(CORROSION)
    assert set(s["folds"].values()) == {0, 1, 2}


def test_deterministic_and_order_independent():
    shuffled = dict(reversed(list(CORROSION.items())))
    assert make_split(CORROSION, 3) == make_split(shuffled, 3)


def test_corrosion_is_balanced():
    s = make_split(CORROSION, 3)
    assert sum(s["corrosion_per_fold"]) == sum(CORROSION.values())
    assert max(s["corrosion_per_fold"]) - min(s["corrosion_per_fold"]) <= max(CORROSION.values())
    assert s["warnings"] == []


def test_fold_without_corrosion_is_reported():
    s = make_split({"A_1": 5, "A_2": 0, "A_3": 0}, 3)
    assert len(s["warnings"]) == 2


def test_too_many_folds_is_refused():
    with pytest.raises(UsageError):
        make_split(CORROSION, 8)
    with pytest.raises(UsageError):
        make_split(CORROSION, 1)


def test_identifier_follows_content():
    a, b = make_split(CORROSION, 3), make_split(CORROSION, 4)
    assert a["split_id"] != b["split_id"] and len(a["split_id"]) == 12
    assert make_split({**CORROSION, "C_9": 1}, 3)["split_id"] != a["split_id"]


def test_write_never_overwrites(tmp_path):
    a, b = make_split(CORROSION, 3), make_split(CORROSION, 4)
    first = write_split(tmp_path, a)
    stamp = first.stat().st_mtime_ns
    assert write_split(tmp_path, a) == first and first.stat().st_mtime_ns == stamp
    second = write_split(tmp_path, b)
    assert first.exists() and second.exists() and first != second
    assert read_json(tmp_path / "current.json") == {"split_id": b["split_id"]}
    assert current_split(tmp_path) == b
