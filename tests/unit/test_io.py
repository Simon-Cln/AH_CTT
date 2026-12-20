import pytest

from defect_detection import io


def test_json_is_deterministic(tmp_path):
    io.write_json(tmp_path / "a.json", {"b": 1, "a": [2, 1], "é": "x"})
    io.write_json(tmp_path / "b.json", {"é": "x", "a": [2, 1], "b": 1})
    assert (tmp_path / "a.json").read_bytes() == (tmp_path / "b.json").read_bytes()
    assert io.read_json(tmp_path / "a.json") == {"a": [2, 1], "b": 1, "é": "x"}
    assert "é" in (tmp_path / "a.json").read_text(encoding="utf-8")


def test_csv_round_trip(tmp_path):
    io.write_csv(tmp_path / "t.csv", ["a", "b"], [[1, "x"], [2, "y|z"]])
    assert io.read_csv(tmp_path / "t.csv") == [{"a": "1", "b": "x"}, {"a": "2", "b": "y|z"}]


def test_output_inside_raw_is_refused(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    io.ensure_outside(raw, tmp_path / "processed")
    for bad in (raw, raw / "sub" / "deeper"):
        with pytest.raises(io.UsageError):
            io.ensure_outside(raw, tmp_path / "processed", bad)


def test_missing_prerequisite_names_the_step(tmp_path):
    with pytest.raises(io.UsageError, match="catalog"):
        io.require(tmp_path / "catalog.json", "catalog")
