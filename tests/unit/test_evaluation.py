import math

import numpy as np
import pytest

from conftest import (
    EVAL_BOXES,
    EVAL_DECLARATION,
    EVAL_SPLIT,
    eval_case,
    eval_points,
    eval_scores,
)
from defect_detection.evaluation import CURVE_RATES, auroc, evaluate, threshold_for
from defect_detection.io import UsageError


def run(fn, rates=None, tiles_links=None, declaration=None, rows=None, **kwargs):
    tiles, links = tiles_links or eval_case()
    rows = eval_scores(tiles, fn) if rows is None else rows
    kwargs.setdefault("main_group", "corrosion")  # tests historiques ; « tous » est testé à part
    return evaluate(
        tiles, links, EVAL_SPLIT, rows, declaration or EVAL_DECLARATION, rates, **kwargs
    )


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
    assert f1["scans"] == ["B_1-01", "B_2-01"]


def test_unverified_and_out_of_part_tiles_are_not_measured():
    def scores(t, i):
        return 99.0 if t["status"] in ("unverified", "out_of_part") else perfect(t, i)

    result = run(scores)
    assert result["main"] == run(perfect)["main"]
    assert [f["n_unverified_scored"] for f in result["folds"]] == [10, 20]
    assert all("unverified_alarms" not in p for f in result["folds"] for p in f["operating_points"])


# --- Seuil par scan (003) ------------------------------------------------------------


def two_scans(t, i):
    """Le second scan de A_1 a des scores plus élevés partout, sans mieux classer son défaut."""
    if t["acquisition_id"] == "A_1-02":
        return 500.0 + (-1.0 if t["status"] == "defective" else i / 1000)
    return perfect(t, i)


def test_a_uniformly_higher_scan_does_not_get_its_defects_for_free():
    result = run(two_scans, tiles_links=eval_case(extra_scan=100))
    scans = {s["acquisition_id"]: s for s in result["scans"]}
    assert scans["A_1-02"]["found"]["corrosion"] == [0, 0]  # sous ses propres tuiles saines
    assert scans["A_1-01"]["found"]["corrosion"] == [2, 2]
    assert at(group(result)["by_fold"], 0.05, fold=0)["found"] == 2
    assert at(group(result)["by_fold"], 0.05, fold=0)["n_defects"] == 3


def test_each_scan_is_measured_as_if_alone():
    def rescaled(t, i):  # un seul scan multiplié par 1000 : rien ne doit changer
        return two_scans(t, i) * (1000 if t["acquisition_id"] == "A_1-01" else 1)

    case = eval_case(extra_scan=100)
    a, b = run(two_scans, tiles_links=case), run(rescaled, tiles_links=case)
    assert a["classes"] == b["classes"] and a["main"] == b["main"]
    for sa, sb in zip(a["scans"], b["scans"], strict=True):
        assert sa["found"] == sb["found"] and sa["auroc"] == sb["auroc"]
        assert [p["false_alarms"] for p in sa["operating_points"]] == [
            p["false_alarms"] for p in sb["operating_points"]
        ]


def test_fold_sums_its_measurable_scans():
    result = run(two_scans, tiles_links=eval_case(extra_scan=100))
    f0 = result["folds"][0]
    assert f0["scans"] == ["A_1-01", "A_1-02"]
    assert (f0["n_healthy"], f0["n_defective"]) == (200, 5)
    p = at(f0["operating_points"], 0.05)
    assert (p["false_alarms"], p["fa_achieved"]) == (10, 0.05)
    assert f0["auroc"]["corrosion"] == 0.5  # moyenne de 1,0 (A_1-01) et 0,0 (A_1-02)


def test_scan_detail_is_reported():
    s = run(perfect)["scans"][0]
    assert (s["acquisition_id"], s["panel_id"], s["fold"]) == ("A_1-01", "A_1", 0)
    assert (s["n_healthy"], s["n_defective"], s["measurable"]) == (100, 4, True)
    assert s["n_defects"] == {"tous": 3, "corrosion": 2, "dark_spots": 0, "scratch": 1}
    assert at(s["operating_points"], 0.05)["false_alarms"] == 5


def test_scan_without_healthy_tiles_is_set_aside():
    result = run(two_scans, tiles_links=eval_case(extra_scan=0))
    assert result["excluded"] == {
        "n_defects": {"tous": 1, "corrosion": 1, "dark_spots": 0, "scratch": 0},
        "scans": [{"acquisition_id": "A_1-02", "n_healthy": 0, "n_defects": 1}],
    }
    assert all(m["n_excluded"] == 1 and m["n_defects"] == 4 for m in result["main"])
    assert result["main"][0]["found"] == run(perfect)["main"][0]["found"]  # ni retrouvé ni manqué
    scan = next(s for s in result["scans"] if s["acquisition_id"] == "A_1-02")
    assert scan["measurable"] is False and scan["operating_points"] == [] and scan["found"] == {}
    assert any("A_1-02 non mesurable" in w for w in result["warnings"])
    assert result["folds"][0]["scans"] == ["A_1-01"]


def test_scan_below_the_minimum_is_not_measurable():
    case = eval_case(extra_scan=99)
    assert run(two_scans, tiles_links=case)["excluded"]["scans"][0]["n_healthy"] == 99
    assert run(two_scans, tiles_links=case, min_healthy=99)["excluded"]["scans"] == []


def test_measured_plus_excluded_is_every_defect():
    result = run(two_scans, tiles_links=eval_case(extra_scan=0))
    types = [c for c in result["classes"] if c["group"] != "tous"]
    by_type = sum(c["n_defects"] for c in types) + sum(
        n for g, n in result["excluded"]["n_defects"].items() if g != "tous"
    )
    everything = result["classes"][0]["n_defects"] + result["excluded"]["n_defects"]["tous"]
    assert by_type == everything == 7


def test_fold_without_measurable_scan_is_not_evaluated():
    tiles, links = eval_case()
    tiles = [t for t in tiles if not (t["panel_id"] == "A_1" and t["status"] == "healthy")]
    result = run(perfect, tiles_links=(tiles, links))
    assert result["folds"][0]["evaluable"] is False
    assert any("lot 0 non évaluable" in w for w in result["warnings"])
    assert group(result)["n_defects"] == 2 and result["main"][0]["n_excluded"] == 2
    assert result["main"][0]["n_folds"] == 1


def test_too_few_healthy_tiles_for_one_alarm_is_flagged():
    result = run(perfect, tiles_links=eval_case(n_healthy=50), min_healthy=10)
    assert any("moins d'une tuile signalée autorisée" in w for w in result["warnings"])
    assert at(result["folds"][0]["operating_points"], 0.01)["fa_achieved"] == 0.0


def test_bad_minimum_is_refused():
    for bad in (0, -1, 1.5, True):
        with pytest.raises(UsageError, match="minimum"):
            run(perfect, min_healthy=bad)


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
    assert [c["group"] for c in result["classes"]] == ["tous", "corrosion", "dark_spots", "scratch"]
    assert [(c["n_defects"], c["low_count"]) for c in result["classes"]] == [
        (6, False),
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


# --- Mesure localisée (004) ----------------------------------------------------------


def background(t, i):
    """Une réaction faible au centre de chaque tuile saine ; rien ailleurs."""
    return [(500, 500, i / 1000)] if t["status"] == "healthy" else []


def localized(extra, case=None, **kwargs):
    """Évalue avec les réactions de fond, plus `extra` : {tuile: [(x, y, score), ...]}."""
    tiles, links = case or eval_case()

    def fn(t, i):
        return background(t, i) + extra.get(t["tile_id"], [])

    return run(
        perfect,
        tiles_links=(tiles, links),
        reactions=eval_points(tiles, fn),
        boxes=EVAL_BOXES,
        **kwargs,
    )


def loc_found(result, rate=0.05, name="corrosion"):
    c = next(c for c in result["localized"]["classes"] if c["group"] == name)
    return at(c["by_rate"], rate)["found"]


def test_reaction_on_the_defect_finds_it():
    result = localized({"A_1-def-002": [(150, 150, 10.0)]})  # dans la boîte de d002
    assert loc_found(result) == 1
    scan = next(s for s in result["localized"]["scans"] if s["acquisition_id"] == "A_1-01")
    assert scan["found"]["corrosion"] == [1, 1]


def test_right_tile_wrong_place_is_found_by_tile_but_not_localized():
    result = localized({"A_1-def-002": [(900, 900, 10.0)]})  # même tuile, coin opposé
    assert at(group(result)["by_rate"], 0.05)["found"] == 4  # par tuile : tout est retrouvé
    assert loc_found(result) == 0


def test_tolerance_accepts_a_close_reaction():
    close = {"A_1-def-002": [(80, 150, 10.0)]}  # 20 px à gauche de la boîte
    assert loc_found(localized(close)) == 1
    assert loc_found(localized(close, tolerance=0)) == 0
    assert localized(close, tolerance=0)["localized"]["tolerance"] == 0.0


def test_reaction_from_the_neighbouring_tile_counts():
    # d001 est à cheval sur def-000 et def-001 ; la réaction vient de def-001.
    result = localized({"A_1-def-001": [(50, 100, 10.0)]})
    assert loc_found(result) == 1


def test_several_reactions_on_one_defect_count_once():
    result = localized({"A_1-def-002": [(150, 150, 10.0), (160, 160, 11.0), (170, 150, 12.0)]})
    assert loc_found(result) == 1
    assert result["localized"]["n_points"] == 300 + 3


def test_localized_is_bounded_by_the_tile_measure_at_zero_tolerance():
    rng = np.random.default_rng(3)
    tiles, links = eval_case()
    reactions = {
        t["tile_id"]: [
            (float(x), float(y), float(v))
            for x, y, v in zip(
                rng.uniform(0, 1024, 3), rng.uniform(0, 1024, 3), rng.random(3), strict=True
            )
        ]
        for t in tiles
    }
    rows = [{"tile_id": t, "score": str(max(v for _, _, v in pts))} for t, pts in reactions.items()]
    result = evaluate(
        tiles,
        links,
        EVAL_SPLIT,
        rows,
        EVAL_DECLARATION,
        reactions=eval_points(tiles, lambda t, i: reactions[t["tile_id"]]),
        boxes=EVAL_BOXES,
        tolerance=0,
    )
    for by_tile, local in zip(result["classes"], result["localized"]["classes"], strict=True):
        assert local["n_defects"] == by_tile["n_defects"] and local["group"] == by_tile["group"]
        for a_, b_ in zip(by_tile["by_rate"], local["by_rate"], strict=True):
            assert b_["found"] <= a_["found"]
    # même échelle de scores : mêmes seuils et mêmes fausses alarmes dans les deux mesures
    for s in result["localized"]["scans"]:
        ref = next(x for x in result["scans"] if x["acquisition_id"] == s["acquisition_id"])
        assert s["operating_points"] == ref["operating_points"]


def test_localized_false_alarms_never_exceed_the_rate():
    result = localized({"A_1-def-002": [(150, 150, 10.0)]})
    for s in result["localized"]["scans"]:
        for p in s["operating_points"]:
            assert p["fa_achieved"] <= p["fa_rate"] + 1e-9
    assert at(result["localized"]["scans"][0]["operating_points"], 0.05)["false_alarms"] == 5


def test_healthy_tile_without_reaction_is_never_in_alarm():
    tiles, links = eval_case()

    def half(t, i):  # une tuile saine sur deux n'a aucune réaction
        return [(500, 500, i / 1000)] if t["status"] == "healthy" and i % 2 == 0 else []

    result = run(perfect, reactions=eval_points(tiles, half), boxes=EVAL_BOXES)
    everything = at(result["localized"]["scans"][0]["operating_points"], 1.0)
    assert everything["false_alarms"] == 50 and everything["fa_achieved"] == 0.5


def test_unmeasurable_scan_is_set_aside_in_both_measures():
    result = localized({"A_1x-def-000": [(150, 150, 10.0)]}, case=eval_case(extra_scan=0))
    assert [s["acquisition_id"] for s in result["localized"]["scans"]] == [
        "A_1-01",
        "B_1-01",
        "B_2-01",
    ]
    assert result["localized"]["main"][0]["n_defects"] == result["main"][0]["n_defects"] == 4
    assert result["localized"]["main"][0]["n_excluded"] == 1
    assert result["localized"]["n_ignored"] == 1  # la réaction du scan non mesurable


def test_reactions_on_unmeasured_tiles_are_ignored():
    result = localized({"A_1-unv-000": [(10, 10, 99.0)], "A_1-out-000": [(10, 10, 99.0)]})
    assert result["localized"]["n_ignored"] == 2
    assert result["localized"]["main"] == localized({})["localized"]["main"]


def test_without_reactions_nothing_changes():
    plain = run(perfect)
    assert plain["localized"] is None and "tolerance" not in plain["protocol"]
    with_reactions = localized({})
    for key in ("scans", "excluded", "folds", "classes", "main", "warnings", "split"):
        assert with_reactions[key] == plain[key]
    assert with_reactions["protocol"]["tolerance"] == 32.0


def test_invalid_reactions_are_refused():
    tiles, _ = eval_case()
    good = eval_points(tiles, background)

    def refuse_reactions(match, rows, **kwargs):
        with pytest.raises(UsageError, match=match):
            run(perfect, reactions=rows, boxes=EVAL_BOXES, **kwargs)

    bad = {"tile_id": "A_1-hea-000", "x": "10", "y": "10", "score": "1"}
    refuse_reactions("inconnue.*Z_9", [*good, {**bad, "tile_id": "Z_9-hea-000"}])
    for field, value in (("x", "-1"), ("y", "1025"), ("x", "nan")):
        refuse_reactions("position hors de la tuile.*A_1-hea-000", [*good, {**bad, field: value}])
    for value in ("", "abc", None):
        refuse_reactions("valeur invalide.*A_1-hea-000", [*good, {**bad, "score": value}])
    refuse_reactions("non fini.*A_1-hea-000", [*good, {**bad, "score": "inf"}])
    for tolerance in (-1, float("nan"), True):
        refuse_reactions("tolérance", good, tolerance=tolerance)
    with pytest.raises(UsageError, match="boîtes"):
        run(perfect, reactions=good)
    with pytest.raises(UsageError, match="boîte absente.*A_1-01-d001"):
        run(perfect, reactions=good, boxes={})


# --- Tous les défauts, sans distinction de type (005) --------------------------------


def run_all(fn, **kwargs):
    return run(fn, main_group="tous", **kwargs)


def test_main_measure_counts_every_defect_by_default():
    tiles, links = eval_case()
    default = evaluate(tiles, links, EVAL_SPLIT, eval_scores(tiles, perfect), EVAL_DECLARATION)
    assert default["protocol"]["main_group"] == "tous"
    assert default == run_all(perfect)
    assert all((m["found"], m["n_defects"], m["n_panels"]) == (6, 6, 3) for m in default["main"])
    assert default["classes"][0]["group"] == "tous"


def test_types_add_up_to_the_main_measure():
    def scores(t, i):  # manque la corrosion de B_2 et la rayure de A_1
        if t["tile_id"] in ("B_2-def-000", "A_1-def-003"):
            return -1.0
        return perfect(t, i)

    result = run_all(scores)
    everything, *types = result["classes"]
    assert everything["n_defects"] == sum(c["n_defects"] for c in types) == 6
    for rate_all, *rate_types in zip(*(c["by_rate"] for c in result["classes"]), strict=True):
        assert rate_all["found"] == sum(r["found"] for r in rate_types)
    assert at(result["main"], 0.05)["found"] == 4
    for s in result["scans"]:
        assert s["found"]["tous"] == [
            sum(v[i] for g, v in s["found"].items() if g != "tous") for i in range(2)
        ]


def test_localized_main_measure_also_counts_every_defect():
    result = localized(
        {"A_1-def-002": [(150, 150, 10.0)], "A_1-def-003": [(150, 150, 10.0)]},
        main_group="tous",
    )
    main = at(result["localized"]["main"], 0.05)
    assert (main["found"], main["n_defects"]) == (2, 6)  # une piqûre et une rayure
    assert loc_found(result, name="tous") == 2 and loc_found(result, name="scratch") == 1


def test_corrosion_as_main_group_gives_the_previous_figures():
    legacy, everything = run(perfect, main_group="corrosion"), run_all(perfect)
    assert legacy["protocol"]["main_group"] == "corrosion"
    assert all((m["found"], m["n_defects"]) == (4, 4) for m in legacy["main"])
    for key in ("scans", "excluded", "folds", "classes", "split"):
        assert legacy[key] == everything[key]


def test_excluded_defects_follow_the_main_group():
    case = eval_case(extra_scan=0)
    assert run_all(perfect, tiles_links=case)["main"][0]["n_excluded"] == 1
    tiles, links = case
    links = [*links, {"tile_id": "A_1x-def-000", "defect_id": "A_1-02-d002", "label": "scratch"}]
    result = run_all(perfect, tiles_links=(tiles, links))
    assert result["main"][0]["n_excluded"] == 2
    assert run(perfect, tiles_links=(tiles, links))["main"][0]["n_excluded"] == 1  # corrosion


def test_unknown_main_group_is_refused():
    with pytest.raises(UsageError, match="rouille.*tous, corrosion"):
        run(perfect, main_group="rouille")
