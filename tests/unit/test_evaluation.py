import math

import numpy as np
import pytest

from conftest import EVAL_DECLARATION, EVAL_SPLIT, eval_case, eval_scores
from defect_detection.evaluation import CURVE_RATES, auroc, evaluate, threshold_for
from defect_detection.io import UsageError


def run(fn, rates=None, tiles_links=None, declaration=None, rows=None):
    tiles, links = tiles_links or eval_case()
    rows = eval_scores(tiles, fn) if rows is None else rows
    return evaluate(tiles, links, EVAL_SPLIT, rows, declaration or EVAL_DECLARATION, rates)


def perfect(t, i):
    return 10.0 if t["status"] == "defective" else i / 1000


def group(result, name="corrosion"):
    return next(c for c in result["classes"] if c["group"] == name)


def at(entries, rate, **where):
    return next(
        e for e in entries if e["fa_rate"] == rate and all(e[k] == v for k, v in where.items())
    )


# --- Règle de seuil ------------------------------------------------------------------


def test_threshold_allows_at_most_the_requested_alarms():
    healthy = np.arange(100.0)
    assert threshold_for(healthy, 0.05) == (94.0, 5)
    assert threshold_for(healthy, 0.001) == (99.0, 0)  # moins d'une alarme autorisée
    assert threshold_for(healthy, 1.0) == (-math.inf, 100)


def test_threshold_with_ties_never_exceeds_the_rate():
    assert threshold_for(np.ones(100), 0.05) == (1.0, 0)
    tied = np.array([0.0] * 90 + [5.0] * 8 + [9.0] * 2)
    assert threshold_for(tied, 0.05) == (5.0, 2)  # les 8 ex æquo ne passent pas
    assert threshold_for(tied, 0.10) == (0.0, 10)


@pytest.mark.parametrize("transform", [np.exp, lambda v: 3 * v + 7, lambda v: v**3])
def test_threshold_depends_only_on_the_order(transform):
    healthy = np.random.default_rng(0).random(500)
    for rate in (0.01, 0.05, 0.2):
        cut, alarms = threshold_for(healthy, rate)
        cut2, alarms2 = threshold_for(transform(healthy), rate)
        assert alarms == alarms2 and cut2 == pytest.approx(transform(cut))


# --- Mesures -------------------------------------------------------------------------


def test_perfect_detector_finds_everything_at_every_rate():
    result = run(perfect)
    for c in result["classes"]:
        assert all(r["recall"] == 1.0 for r in c["by_rate"])
    for f in result["folds"]:
        assert f["auroc"]["corrosion"] == 1.0 and f["auroc"]["tous"] == 1.0
    main = result["main"]
    assert [m["fa_rate"] for m in main] == [0.01, 0.05]
    assert all((m["found"], m["n_defects"], m["n_panels"]) == (4, 4, 3) for m in main)
    assert all(m["mean"] == 1.0 and m["std"] == 0.0 and m["n_folds"] == 2 for m in main)


def test_inverted_detector_finds_nothing_until_everything_alarms():
    result = run(lambda t, i: -10.0 if t["status"] == "defective" else i / 1000)
    rates = {r["fa_rate"]: r["recall"] for r in group(result)["by_rate"]}
    assert all(v == 0.0 for rate, v in rates.items() if rate < 1.0) and rates[1.0] == 1.0
    assert result["folds"][0]["auroc"]["corrosion"] == 0.0


def test_constant_scores_have_no_discriminating_power():
    result = run(lambda t, i: 1.0)
    assert all(m["found"] == 0 for m in result["main"])
    for f in result["folds"]:
        assert f["auroc"]["tous"] == 0.5
        assert all(p["false_alarms"] == 0 for p in f["operating_points"] if p["fa_rate"] < 1)


def test_defect_on_several_tiles_counts_once_and_needs_only_one_tile():
    # d001 touche def-000 (score bas) et def-001 (score haut) ; d002 (def-002) reste bas.
    def scores(t, i):
        if t["tile_id"] == "A_1-def-001":
            return 10.0
        return -1.0 if t["status"] == "defective" else i / 1000

    c = group(run(scores))
    assert at(c["by_fold"], 0.05, fold=0) == {
        "fold": 0,
        "fa_rate": 0.05,
        "n_defects": 2,
        "found": 1,
        "recall": 0.5,
    }
    assert c["n_defects"] == 4  # corrosion et pit_corrosion réunis, une fois chacun


def test_unverified_alarms_are_counted_apart():
    def scores(t, i):
        return 5.0 if t["status"] == "unverified" else perfect(t, i)

    result = run(scores)
    for f in result["folds"]:
        p = at(f["operating_points"], 0.05)
        assert p["unverified_alarms"] == f["n_unverified_scored"] > 0
        assert p["false_alarms"] == math.floor(0.05 * f["n_healthy"])
    assert result["main"] == run(perfect)["main"]


def test_out_of_part_tiles_change_nothing():
    high = run(lambda t, i: 99.0 if t["status"] == "out_of_part" else perfect(t, i))
    assert high["main"] == run(perfect)["main"]
    assert high["folds"][0]["operating_points"] == run(perfect)["folds"][0]["operating_points"]


def test_optional_tiles_may_be_left_unscored():
    tiles, links = eval_case()
    rows = [r for r in eval_scores(tiles, perfect) if "-unv-" not in r["tile_id"]]
    rows = [r for r in rows if "-out-" not in r["tile_id"]]
    result = run(perfect, rows=rows)
    assert result["folds"][0]["n_unverified_scored"] == 0
    assert result["main"] == run(perfect)["main"]


def test_thresholds_are_set_per_fold_so_scale_does_not_matter():
    def mixed(t, i):  # corrosion de B_2 sous le niveau sain, les autres au-dessus
        if t["tile_id"] == "B_2-def-000":
            return -1.0
        return perfect(t, i)

    def rescaled(t, i):  # lot 1 multiplié par 1000 : ordre inchangé dans chaque lot
        return mixed(t, i) * (1000 if t["panel_id"].startswith("B") else 1)

    a, b = run(mixed), run(rescaled)
    assert group(a)["by_fold"] == group(b)["by_fold"]
    assert at(group(a)["by_fold"], 0.05, fold=1)["recall"] == 0.5
    assert a["main"] == b["main"]


def test_aggregation_and_per_panel_detail():
    def scores(t, i):
        if t["tile_id"] == "B_2-def-000":
            return -1.0
        return perfect(t, i)

    result = run(scores)
    m = at(result["main"], 0.05)
    assert (m["found"], m["recall"]) == (3, 0.75)
    assert m["mean"] == 0.75 and m["std"] == pytest.approx(0.353553, abs=1e-6)  # lots : 1 et 0,5
    panels = {b["panel_id"]: b for b in group(result)["by_panel"] if b["fa_rate"] == 0.05}
    assert {p: (b["found"], b["n_defects"]) for p, b in panels.items()} == {
        "A_1": (2, 2),
        "B_1": (1, 1),
        "B_2": (0, 1),
    }
    assert result["split"]["split_id"] == EVAL_SPLIT["split_id"]
    assert result["declaration"] == EVAL_DECLARATION


def test_effectives_are_reported_per_fold():
    f0, f1 = run(perfect)["folds"]
    assert (f0["panels"], f0["n_healthy"], f0["n_defective"]) == (["A_1"], 100, 4)
    assert (f1["panels"], f1["n_healthy"], f1["n_defective"]) == (["B_1", "B_2"], 200, 3)
    assert at(f1["operating_points"], 0.05)["fa_achieved"] == 0.05


def test_fold_without_healthy_tiles_is_not_evaluated():
    tiles, links = eval_case()
    tiles = [t for t in tiles if not (t["panel_id"] == "A_1" and t["status"] == "healthy")]
    result = run(perfect, tiles_links=(tiles, links))
    assert result["folds"][0]["evaluable"] is False
    assert any("lot 0 non évaluable" in w for w in result["warnings"])
    assert group(result)["n_defects"] == 2  # seuls les défauts du lot 1 comptent


def test_too_few_healthy_tiles_is_flagged():
    result = run(perfect, tiles_links=eval_case(n_healthy=50))
    assert any("moins d'une fausse alarme autorisée" in w for w in result["warnings"])
    assert at(result["folds"][0]["operating_points"], 0.01)["fa_achieved"] == 0.0


# --- Courbe, séparation, classes -----------------------------------------------------


def test_curve_is_non_decreasing():
    rng = np.random.default_rng(1)
    noise = {}

    def noisy(t, i):
        return noise.setdefault(t["tile_id"], float(rng.random()))

    for c in run(noisy)["classes"]:
        recalls = [r["recall"] for r in c["by_rate"]]
        assert [r["fa_rate"] for r in c["by_rate"]] == CURVE_RATES
        assert recalls == sorted(recalls) and recalls[-1] == 1.0


def test_auroc_known_values():
    assert auroc(np.array([3.0, 4.0]), np.array([1.0, 2.0])) == 1.0
    assert auroc(np.array([1.0, 2.0]), np.array([3.0, 4.0])) == 0.0
    assert auroc(np.array([1.0, 1.0]), np.array([1.0, 1.0, 1.0])) == 0.5
    assert auroc(np.array([2.0, 0.0]), np.array([1.0])) == 0.5
    assert auroc(np.array([]), np.array([1.0])) is None


def test_classes_are_reported_separately_with_low_count_flag():
    result = run(perfect)
    assert [c["group"] for c in result["classes"]] == ["corrosion", "dark_spots", "scratch"]
    assert [(c["n_defects"], c["low_count"]) for c in result["classes"]] == [
        (4, True),
        (1, True),
        (1, True),
    ]
    assert sum("effectif faible" in w for w in result["warnings"]) == 3


# --- Refus ---------------------------------------------------------------------------


def refuse(match, **kwargs):
    with pytest.raises(UsageError, match=match):
        run(perfect, **kwargs)


def test_outdated_split_is_refused_and_both_are_named():
    refuse("vieux.*abc123def456", declaration={**EVAL_DECLARATION, "split_id": "vieux"})


@pytest.mark.parametrize(
    "field", ["split_id", "method", "params", "code_version", "seed", "cross_validated"]
)
def test_missing_declaration_field_is_refused(field):
    refuse(field, declaration={k: v for k, v in EVAL_DECLARATION.items() if k != field})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("method", "a/b"),
        ("method", ""),
        ("params", [1]),
        ("code_version", " "),
        ("seed", "0"),
        ("seed", True),
        ("cross_validated", False),
    ],
)
def test_malformed_declaration_is_refused(field, value):
    refuse(field, declaration={**EVAL_DECLARATION, field: value})


def test_missing_scores_are_refused_with_examples():
    tiles, _ = eval_case()
    rows = [
        r for r in eval_scores(tiles, perfect) if r["tile_id"] not in ("A_1-def-000", "B_1-hea-007")
    ]
    refuse("2 tuiles.*A_1-def-000.*B_1-hea-007", rows=rows)


def test_unknown_duplicate_and_invalid_scores_are_refused():
    tiles, _ = eval_case()
    rows = eval_scores(tiles, perfect)
    refuse("inconnue.*Z_9-hea-000", rows=[*rows, {"tile_id": "Z_9-hea-000", "score": "1"}])
    refuse("double.*A_1-hea-000", rows=[*rows, rows[0]])
    for bad in ("", "abc", "nan", "inf", None):
        refuse("A_1-hea-000", rows=[{"tile_id": "A_1-hea-000", "score": bad}, *rows[1:]])


def test_bad_rates_are_refused():
    refuse("taux", rates=[0.0])
    refuse("taux", rates=[1.5])
