"""Outil de détection, avec un descripteur factice (aucun modèle lourd)."""

import numpy as np
import pytest

from conftest import save, snapshot
from defect_detection import detect_cli, io
from defect_detection.detect import (
    detect_scan,
    find_zones,
    load_model,
    response_map,
    threshold_for_share,
)

W, H, TILE, OVERLAP, CELL = 96, 160, 32, 8, 8
INFO = {
    "name": "essai",
    "descriptor": {"model": "factice", "input_size": 32, "crops": 1},
    "tile_size": TILE,
    "overlap": OVERLAP,
    "training": {"target": "all", "n_defects": 3, "n_panels": 1, "panels": ["C_1"]},
    "code_version": "abc1234",
    "cross_validation": {"method": "essai-cv", "per_tile": "164 / 206", "localized": "138 / 206"},
}


def describe(arrays: np.ndarray) -> np.ndarray:
    """Descripteur factice : luminosité moyenne et contraste de chaque case de 8 px."""
    b, h, w = arrays.shape
    cells = arrays.reshape(b, h // CELL, CELL, w // CELL, CELL).astype(np.float32) / 255
    mean, std = cells.mean(axis=(2, 4)), cells.std(axis=(2, 4))
    return np.stack([mean, std], axis=-1).reshape(b, -1, 2)


MODEL = {"w": np.array([-1.0, 0.0], dtype=np.float32), "b": 0.0, "info": INFO}  # sombre = suspect


def scan_image() -> np.ndarray:
    """Pièce claire, bande noire hors pièce à gauche, deux taches sombres."""
    a = np.full((H, W), 200, dtype=np.uint8)
    a[:, :32] = 0  # hors pièce
    a[40:48, 48:56] = 40  # tache A : une case, la plus sombre
    a[104:112, 72:88] = 80  # tache B : deux cases
    return a


@pytest.fixture
def scan(tmp_path):
    path = tmp_path / "raw" / "C_9.png"
    save(path, scan_image())
    return path


def run(scan, tmp_path, share=0.02, name="out", merge_distance=0, min_cells=1):
    """Réglages neutres par défaut (ceux de 006) ; le regroupement est testé à part."""
    return detect_scan(
        scan,
        MODEL,
        describe,
        share,
        tmp_path / name,
        merge_distance=merge_distance,
        min_cells=min_cells,
    )


def test_response_map_has_one_value_per_cell_and_none_outside_the_part():
    heat, cell = response_map(scan_image(), describe, MODEL["w"], MODEL["b"], TILE, OVERLAP)
    assert cell == CELL and heat.shape == (H // CELL, W // CELL)
    assert np.isneginf(heat[:, :4]).all()  # bande noire
    assert np.isfinite(heat[:, 4:]).all()
    assert heat[5, 6] == pytest.approx(-40 / 255)  # tache A
    assert heat[13, 9] == pytest.approx(-80 / 255) and heat[0, 5] == pytest.approx(-200 / 255)


def test_zones_are_ranked_and_written(scan, tmp_path):
    summary = run(scan, tmp_path)
    zones = io.read_csv(tmp_path / "out" / "zones.csv")
    assert [(z["rank"], z["x0"], z["y0"], z["x1"], z["y1"]) for z in zones] == [
        ("1", "48", "40", "56", "48"),
        ("2", "72", "104", "88", "112"),
    ]
    assert [(z["n_cells"], z["area_px"]) for z in zones] == [("1", "64"), ("2", "128")]
    assert float(zones[0]["score"]) > float(zones[1]["score"])
    assert summary["n_zones"] == 2 and summary["flagged_cells"] == 3
    assert summary["part_cells"] == 160 and summary["cell_px"] == CELL
    assert (summary["width"], summary["height"], summary["scan"]) == (W, H, "C_9.png")
    assert (tmp_path / "out" / "carte.jpg").stat().st_size > 0
    assert io.read_json(tmp_path / "out" / "resume.json") == summary


def test_zones_stay_inside_the_image_and_on_the_part(scan, tmp_path):
    run(scan, tmp_path, share=1.0)
    for z in io.read_csv(tmp_path / "out" / "zones.csv"):
        assert 32 <= int(z["x0"]) < int(z["x1"]) <= W and 0 <= int(z["y0"]) < int(z["y1"]) <= H


def test_two_runs_are_identical_and_the_scan_is_untouched(scan, tmp_path):
    before = snapshot(scan.parent)
    run(scan, tmp_path, name="a")
    run(scan, tmp_path, name="b")
    for name in ("zones.csv", "resume.json"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()
    assert snapshot(scan.parent) == before


def test_share_sets_how_much_is_flagged(scan, tmp_path):
    strict, wide = run(scan, tmp_path, 0.01, "strict"), run(scan, tmp_path, 0.02, "wide")
    assert (strict["flagged_cells"], wide["flagged_cells"]) == (1, 3)
    for s in (strict, wide):
        assert s["share_flagged"] <= s["share_requested"]
    heat, cell = response_map(scan_image(), describe, MODEL["w"], MODEL["b"], TILE, OVERLAP)
    small = np.isfinite(heat) & (heat > strict["threshold"])
    large = np.isfinite(heat) & (heat > wide["threshold"])
    assert (small & ~large).sum() == 0 and large.sum() > small.sum()


def test_threshold_for_share():
    heat = np.array([[5.0, 4.0, 4.0, 1.0, -np.inf]])
    assert threshold_for_share(heat, 0.25) == (4.0, 1)
    assert threshold_for_share(heat, 0.5) == (4.0, 1)  # les ex æquo du seuil ne passent pas
    assert threshold_for_share(heat, 0.75) == (1.0, 3)
    assert threshold_for_share(heat, 1.0) == (-np.inf, 4)
    assert threshold_for_share(heat, 0.1) == (None, 0)


def test_find_zones_groups_neighbours_by_a_side():
    heat = np.array([[9.0, 9.0, 0.0], [0.0, 0.0, 8.0], [7.0, 0.0, 8.0]])
    zones, dropped = find_zones(heat, 1.0, 10, 30, 30)
    assert dropped == {"n_zones_dropped": 0, "dropped_cells": 0}
    assert [(z["rank"], z["n_cells"], z["x0"], z["y0"], z["x1"], z["y1"]) for z in zones] == [
        (1, 2, 0, 0, 20, 10),
        (2, 2, 20, 10, 30, 30),  # ne touche la première que par un coin
        (3, 1, 0, 20, 10, 30),
    ]
    assert find_zones(heat, None, 10, 30, 30)[0] == []


def test_nothing_to_flag_is_not_an_error(scan, tmp_path):
    summary = run(scan, tmp_path, share=0.001)
    assert summary["n_zones"] == 0 and summary["threshold"] is None
    assert io.read_csv(tmp_path / "out" / "zones.csv") == []


@pytest.mark.parametrize("share", [0, -0.1, 1.5, True, "0.1"])
def test_invalid_share_is_refused(scan, tmp_path, share):
    with pytest.raises(io.UsageError, match="part de surface"):
        run(scan, tmp_path, share=share)
    assert not (tmp_path / "out").exists()


def test_warning_when_the_panel_was_used_for_training(tmp_path):
    seen, new = tmp_path / "raw" / "C_1-gamma_2.png", tmp_path / "raw" / "C_9.png"
    save(seen, scan_image())
    save(new, scan_image())
    assert any("C_1 a servi" in w for w in run(seen, tmp_path, name="seen")["warnings"])
    assert run(new, tmp_path, name="new")["warnings"] == []


def test_summary_says_what_the_result_is_worth(scan, tmp_path):
    summary = run(scan, tmp_path)
    text = " ".join(summary["reading"])
    assert "pas des défauts certifiés" in text and "signale toujours quelque chose" in text
    assert "164 / 206" in text and "138 / 206" in text
    assert summary["model"] == INFO


def test_scan_without_any_part(tmp_path):
    path = tmp_path / "raw" / "C_9.png"
    save(path, np.zeros((H, W), dtype=np.uint8))
    summary = run(path, tmp_path)
    assert summary["n_zones"] == 0 and summary["part_cells"] == 0
    assert any("aucune pièce" in w for w in summary["warnings"])


def test_unusable_scans_are_refused(tmp_path):
    small = tmp_path / "raw" / "C_9.png"
    save(small, np.full((16, 16), 200, dtype=np.uint8))
    with pytest.raises(io.UsageError, match="trop petit"):
        run(small, tmp_path)
    broken = tmp_path / "raw" / "C_8.png"
    broken.write_bytes(b"pas une image")
    with pytest.raises(io.UsageError, match="inutilisable"):
        run(broken, tmp_path)
    with pytest.raises(io.UsageError, match="introuvable"):
        run(tmp_path / "raw" / "absent.png", tmp_path)
    assert not (tmp_path / "out").exists()


@pytest.fixture
def model_dir(tmp_path):
    folder = tmp_path / "models" / "essai"
    folder.mkdir(parents=True)
    np.savez(folder / "model.npz", w=MODEL["w"], b=np.array([0.0], dtype=np.float32))
    io.write_json(folder / "model.json", INFO)
    return folder


def test_model_is_read_back_or_its_absence_explained(model_dir, tmp_path):
    model = load_model(model_dir)
    assert model["info"] == INFO and model["b"] == 0.0 and np.array_equal(model["w"], MODEL["w"])
    with pytest.raises(io.UsageError, match="probe_dino.py.*--final"):
        load_model(tmp_path / "models" / "absent")


def test_command(scan, model_dir, tmp_path, capsys):
    def factory(info):
        assert info == INFO
        return describe

    out = tmp_path / "detections"
    base = ["scan", str(scan), "--model-dir", str(model_dir), "--raw-dir", str(scan.parent)]
    assert detect_cli.main([*base, "--out-dir", str(out), "--share", "0.02"], factory) == 0
    out_text = capsys.readouterr().out
    assert "zones suspectes listées : 1 (trop petites, non listées : 0)" in out_text
    assert sorted(p.name for p in out.iterdir()) == ["carte.jpg", "resume.json", "zones.csv"]

    before = snapshot(scan.parent)
    assert detect_cli.main([*base, "--out-dir", str(scan.parent / "sortie")], factory) == 2
    assert "données brutes" in capsys.readouterr().err and snapshot(scan.parent) == before
    assert (
        detect_cli.main(
            [*base[:2], "--model-dir", str(tmp_path / "x"), "--out-dir", str(out)], factory
        )
        == 2
    )
    assert detect_cli.main(["scan", "absent.png", "--model-dir", str(model_dir)], factory) == 2
    assert detect_cli.main([*base, "--out-dir", str(out), "--share", "2"], factory) == 2


# --- Une liste lisible (007) ---------------------------------------------------------

GRID = np.array(
    [
        [9.0, 0.0, 8.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 5.0],
        [0.0, 7.0, 0.0, 0.0, 0.0, 0.0, 0.0],
    ]
)


def listed(zones):
    return [
        (z["rank"], z["n_cells"], z["x0"], z["y0"], z["x1"], z["y1"], z["score"]) for z in zones
    ]


def test_close_cells_form_one_zone_and_far_ones_stay_apart():
    apart, _ = find_zones(GRID, 1.0, 10, 70, 40)
    assert [z["n_cells"] for z in apart] == [1, 1, 1, 1]
    merged, dropped = find_zones(GRID, 1.0, 10, 70, 40, merge_distance=20)
    assert listed(merged) == [
        (1, 2, 0, 0, 30, 10, 9.0),
        (2, 1, 10, 30, 20, 40, 7.0),
        (3, 1, 60, 20, 70, 30, 5.0),
    ]
    assert merged[0]["area_px"] == 200  # deux cases signalées, pas toute la boîte
    assert dropped == {"n_zones_dropped": 0, "dropped_cells": 0}
    everything, _ = find_zones(GRID, 1.0, 10, 70, 40, merge_distance=40)
    assert listed(everything) == [(1, 4, 0, 0, 70, 40, 9.0)]


def test_small_zones_are_left_out_and_counted():
    zones, dropped = find_zones(GRID, 1.0, 10, 70, 40, merge_distance=20, min_cells=2)
    assert listed(zones) == [(1, 2, 0, 0, 30, 10, 9.0)]
    assert dropped == {"n_zones_dropped": 2, "dropped_cells": 2}
    none, dropped = find_zones(GRID, 1.0, 10, 70, 40, min_cells=2)
    assert none == [] and dropped == {"n_zones_dropped": 4, "dropped_cells": 4}


def test_summary_tells_what_was_left_out(scan, tmp_path):
    summary = detect_scan(scan, MODEL, describe, 0.02, tmp_path / "out")  # réglages par défaut
    assert (summary["merge_distance_px"], summary["min_cells"]) == (128, 2)
    zones = io.read_csv(tmp_path / "out" / "zones.csv")
    kept = sum(int(z["n_cells"]) for z in zones)
    assert kept + summary["dropped_cells"] == summary["flagged_cells"] == 3
    # à 128 px les deux taches (écart de 8 cases de 8 px) se regroupent en une zone de 3 cases
    assert [(z["rank"], z["n_cells"]) for z in zones] == [("1", "3")]
    assert summary["n_zones_dropped"] == 0
    assert any("très petites zones" in line for line in summary["reading"])


def test_grouping_does_not_change_what_is_flagged(scan, tmp_path):
    neutral = run(scan, tmp_path, name="neutre")
    grouped = run(scan, tmp_path, name="groupe", merge_distance=16, min_cells=2)
    for key in ("threshold", "flagged_cells", "share_flagged", "part_cells"):
        assert neutral[key] == grouped[key]
    assert (neutral["n_zones"], grouped["n_zones"], grouped["n_zones_dropped"]) == (2, 1, 1)
    assert grouped["dropped_cells"] == 1


@pytest.mark.parametrize(("merge_distance", "min_cells"), [(-1, 1), (1.5, 1), (0, 0), (0, True)])
def test_invalid_grouping_settings_are_refused(scan, tmp_path, merge_distance, min_cells):
    with pytest.raises(io.UsageError, match="regroupement|taille minimale"):
        run(scan, tmp_path, merge_distance=merge_distance, min_cells=min_cells)
    assert not (tmp_path / "out").exists()


# --- Regroupement rapide (008) : mêmes zones que le parcours case par case -----------


def reference_zones(heat, cut, cell, width, height, merge_distance, min_cells):
    """Parcours case par case de 007, gardé ici comme référence."""
    mask = np.isfinite(heat) & (heat > cut)
    reach = merge_distance // cell
    if reach <= 0:
        offsets = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    else:
        span = range(-reach, reach + 1)
        offsets = [(di, dj) for di in span for dj in span if (di, dj) != (0, 0)]
    seen = np.zeros_like(mask)
    zones, n_dropped, cells_dropped = [], 0, 0
    for i0, j0 in zip(*np.nonzero(mask), strict=True):
        if seen[i0, j0]:
            continue
        stack, members = [(int(i0), int(j0))], []
        seen[i0, j0] = True
        while stack:
            i, j = stack.pop()
            members.append((i, j))
            for di, dj in offsets:
                a, c = i + di, j + dj
                if (
                    0 <= a < mask.shape[0]
                    and 0 <= c < mask.shape[1]
                    and mask[a, c]
                    and not seen[a, c]
                ):
                    seen[a, c] = True
                    stack.append((a, c))
        if len(members) < min_cells:
            n_dropped, cells_dropped = n_dropped + 1, cells_dropped + len(members)
            continue
        rows, cols = [m[0] for m in members], [m[1] for m in members]
        zones.append(
            (
                min(cols) * cell,
                min(rows) * cell,
                min((max(cols) + 1) * cell, width),
                min((max(rows) + 1) * cell, height),
                len(members),
                round(float(max(heat[m] for m in members)), 6),
            )
        )
    return sorted(zones, key=lambda z: (-z[5], z[1], z[0])), n_dropped, cells_dropped


@pytest.mark.parametrize("merge_distance", [0, 8, 16, 24, 32, 40])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_fast_grouping_matches_the_cell_by_cell_walk(merge_distance, seed):
    rng = np.random.default_rng(seed)
    heat = rng.random((40, 55))
    heat[rng.random(heat.shape) < 0.1] = -np.inf  # hors pièce
    heat[:3, :4] = 0.99  # un amas dans un coin, pour les effets de bord
    for min_cells in (1, 3):
        zones, dropped = find_zones(heat, 0.9, 8, 55 * 8, 40 * 8, merge_distance, min_cells)
        got = [(z["x0"], z["y0"], z["x1"], z["y1"], z["n_cells"], z["score"]) for z in zones]
        want, n_dropped, cells_dropped = reference_zones(
            heat, 0.9, 8, 55 * 8, 40 * 8, merge_distance, min_cells
        )
        assert got == want
        assert dropped == {"n_zones_dropped": n_dropped, "dropped_cells": cells_dropped}


def test_progress_is_reported_batch_by_batch():
    seen = []
    heat, cell = response_map(
        scan_image(),
        describe,
        MODEL["w"],
        MODEL["b"],
        TILE,
        OVERLAP,
        batch_size=4,
        on_batch=seen.append,
    )
    assert len(seen) > 1 and seen[-1]["done"] <= seen[-1]["total"] == 4 * 7
    assert [b["done"] for b in seen] == sorted(b["done"] for b in seen)
    assert all((b["cell"], b["cells"], b["rows"], b["cols"]) == (CELL, 4, 20, 12) for b in seen)
    rebuilt = np.full(heat.shape, -np.inf, dtype=np.float32)
    for b in seen:
        for i, j, values in b["tiles"]:
            view = rebuilt[i : i + 4, j : j + 4]
            np.maximum(view, values[: view.shape[0], : view.shape[1]], out=view)
    assert np.array_equal(rebuilt, heat)  # les lots suffisent à reconstruire la carte
