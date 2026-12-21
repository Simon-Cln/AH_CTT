"""Références et évaluation, par les commandes, sur le jeu synthétique."""

import pytest

from conftest import snapshot
from defect_detection import cli, eval_cli
from defect_detection.io import read_csv, read_json, write_csv, write_json


@pytest.fixture
def env(dataset):
    root = dataset.root
    common = [
        "--raw-dir",
        str(dataset.raw),
        "--out-dir",
        str(root / "processed"),
        "--splits-dir",
        str(root / "splits"),
    ]
    assert cli.main(["all", *common, "--tile-size", "32", "--overlap", "8", "--folds", "3"]) == 0
    return root, common


def run_args(root, method):
    pred = root / "processed" / "predictions" / method
    return [
        "--scores",
        str(pred / "scores.csv"),
        "--declaration",
        str(pred / "declaration.json"),
        "--min-healthy",
        "10",  # le jeu synthétique a peu de tuiles par scan
    ]


def socle(root):
    out = root / "processed"
    names = ["catalog.json", "annotations.json", "tiles.csv", "tile_defects.csv", "report.md"]
    return {n: (out / n).read_bytes() for n in names} | {"splits": snapshot(root / "splits")}


@pytest.mark.parametrize("method", ["random", "pixels"])
def test_baseline_then_evaluation(env, dataset, method, capsys):
    root, common = env
    raw_before, socle_before = snapshot(dataset.raw), socle(root)

    assert eval_cli.main(["baseline", *common, "--method", method]) == 0
    assert eval_cli.main(["run", *common, *run_args(root, method)]) == 0
    assert "défauts retrouvés" in capsys.readouterr().out

    split_id = read_json(root / "splits" / "current.json")["split_id"]
    target = root / "processed" / "evaluations" / f"{method}-{split_id}"
    result = read_json(target / "results.json")
    assert result["declaration"]["method"] == method
    assert result["split"]["split_id"] == split_id
    # 7 défauts dans le jeu synthétique ; les 3 de F_1 sont dans un lot sans tuile saine
    # (annotation incomplète), donc non évaluable.
    assert result["classes"][0]["group"] == "tous" and result["classes"][0]["n_defects"] == 4
    assert result["main"][0]["n_excluded"] == 3
    assert sum("non évaluable" in w for w in result["warnings"]) == 1
    assert (target / "report.md").read_text(encoding="utf-8").startswith(f"# Évaluation : {method}")

    first = (target / "results.json").read_bytes()
    assert eval_cli.main(["run", *common, *run_args(root, method)]) == 0  # identique : accepté
    assert (target / "results.json").read_bytes() == first
    assert snapshot(dataset.raw) == raw_before and socle(root) == socle_before


def test_refusal_writes_nothing(env, capsys):
    root, common = env
    assert eval_cli.main(["baseline", *common, "--method", "random"]) == 0
    pred = root / "processed" / "predictions" / "random"
    declaration = read_json(pred / "declaration.json")
    write_json(pred / "bad.json", {**declaration, "split_id": "perime"})
    code = eval_cli.main(
        [
            "run",
            *common,
            "--scores",
            str(pred / "scores.csv"),
            "--declaration",
            str(pred / "bad.json"),
        ]
    )
    err = capsys.readouterr().err
    assert code == 2 and "perime" in err and declaration["split_id"] in err
    assert not (root / "processed" / "evaluations").exists()


def test_existing_result_is_not_silently_replaced(env, capsys):
    root, common = env
    assert eval_cli.main(["baseline", *common, "--method", "random", "--seed", "1"]) == 0
    assert eval_cli.main(["run", *common, *run_args(root, "random")]) == 0
    assert eval_cli.main(["baseline", *common, "--method", "random", "--seed", "2"]) == 0
    assert eval_cli.main(["run", *common, *run_args(root, "random")]) == 2
    assert "--force" in capsys.readouterr().err
    assert eval_cli.main(["run", *common, *run_args(root, "random"), "--force"]) == 0
    split_id = read_json(root / "splits" / "current.json")["split_id"]
    result = read_json(root / "processed" / "evaluations" / f"random-{split_id}" / "results.json")
    assert result["declaration"]["seed"] == 2


def test_missing_prerequisites_exit_2(dataset, capsys):
    common = ["--raw-dir", str(dataset.raw), "--out-dir", str(dataset.root / "processed")]
    assert eval_cli.main(["baseline", *common, "--method", "random"]) == 2
    assert "defects-data" in capsys.readouterr().err


def test_missing_score_file_exits_2(env):
    root, common = env
    assert eval_cli.main(["run", *common, "--scores", "absent.csv", "--declaration", "x"]) == 2


def test_localized_measure_through_the_command(env, capsys):
    root, common = env
    assert eval_cli.main(["baseline", *common, "--method", "random"]) == 0
    pred = root / "processed" / "predictions" / "random"
    scores = read_csv(pred / "scores.csv")
    write_csv(
        pred / "points.csv",
        ["tile_id", "x", "y", "score"],
        [[r["tile_id"], 5, 5, r["score"]] for r in scores],
    )
    args = [*run_args(root, "random"), "--points", str(pred / "points.csv")]
    assert eval_cli.main(["run", *common, *args]) == 0
    assert "au bon endroit" in capsys.readouterr().out
    split_id = read_json(root / "splits" / "current.json")["split_id"]
    target = root / "processed" / "evaluations" / f"random-{split_id}"
    result = read_json(target / "results.json")
    assert result["localized"]["tolerance"] == 32.0 and result["localized"]["n_points"] > 0
    assert "## Au bon endroit ?" in (target / "report.md").read_text(encoding="utf-8")

    before = (target / "results.json").read_bytes()
    write_csv(pred / "bad.csv", ["tile_id", "x", "y", "score"], [[scores[0]["tile_id"], -3, 5, 1]])
    bad = [*run_args(root, "random"), "--points", str(pred / "bad.csv"), "--force"]
    assert eval_cli.main(["run", *common, *bad]) == 2
    assert "position hors de la tuile" in capsys.readouterr().err
    assert (target / "results.json").read_bytes() == before
    assert eval_cli.main(["run", *common, *args, "--tolerance", "-1"]) == 2
    assert eval_cli.main(["run", *common, *run_args(root, "random"), "--points", "absent.csv"]) == 2


def test_main_group_option(env, capsys):
    root, common = env
    assert eval_cli.main(["baseline", *common, "--method", "random"]) == 0
    args = run_args(root, "random")
    assert eval_cli.main(["run", *common, *args, "--main-group", "corrosion"]) == 0
    assert "défauts « corrosion » retrouvés" in capsys.readouterr().out
    assert eval_cli.main(["run", *common, *args, "--main-group", "rouille", "--force"]) == 2
    assert "rouille" in capsys.readouterr().err
