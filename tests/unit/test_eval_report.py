from conftest import (
    EVAL_BOXES,
    EVAL_DECLARATION,
    EVAL_SPLIT,
    eval_case,
    eval_points,
    eval_scores,
)
from defect_detection.eval_report import build_eval_report
from defect_detection.evaluation import evaluate


def report(fn):
    tiles, links = eval_case()
    result = evaluate(tiles, links, EVAL_SPLIT, eval_scores(tiles, fn), EVAL_DECLARATION)
    return build_eval_report(result), result


def scores(t, i):
    if t["tile_id"] == "B_2-def-000":
        return -1.0
    return 10.0 if t["status"] == "defective" else i / 1000


def test_main_measure_comes_first_with_its_effectives():
    text, _ = report(scores)
    head = text.split("## Avertissements")[0]
    assert head.startswith("# Évaluation : essai")
    assert "abc123def456" in head and "abc1234" in head
    assert "| 5.0 % | 5 / 6 | 83.3 % | 83.3 % ± 23.6 | 2 | 3 | 0 |" in head
    assert "scan par scan" in head and "par acquisition" in head


def test_every_fold_row_gives_counts():
    text, result = report(scores)
    section = text.split("## Par lot")[1].split("\n## ")[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")][1:]
    assert len(rows) == 2 * len(result["protocol"]["fa_rates"])
    assert "| 1 | B_1, B_2 | 5.0 % | 2 / 3 | 66.7 % | 200 | 10 (5.0 %) |" in section


def test_other_sections_are_present():
    text, _ = report(scores)
    for needle in (
        "## Par panneau",
        "| B_2 | 1 | 5.0 % | 0 / 1 | 0.0 % |",
        "## Détail par type de défaut",
        "effectif faible, non concluant",
        "## Courbe",
        "## Séparation globale",
        '"cross_validated": true',
        "## Conventions du protocole",
        "- classe scratch : effectif faible",
    ):
        assert needle in text


def test_scans_and_excluded_defects_are_listed():
    text, _ = report(scores)
    assert "| B_2-01 | 1 | 100 | 1 | 0 | 0 | 0.000 |" in text
    assert "## Défauts écartés de la mesure\n\nAucun." in text

    tiles, links = eval_case(extra_scan=0)
    result = evaluate(tiles, links, EVAL_SPLIT, eval_scores(tiles, scores), EVAL_DECLARATION)
    text = build_eval_report(result)
    assert "| 5.0 % | 5 / 6 | 83.3 % | 83.3 % ± 23.6 | 2 | 3 | 1 |" in text
    assert "| A_1-02 | 0 | 0 | 1 | non mesurable | non mesurable | — |" in text
    assert "| A_1-02 | 0 | 1 |" in text and "Par type : 1 corrosion." in text


def test_both_measures_are_shown_side_by_side():
    text, _ = report(scores)
    assert "Mesure localisée non demandée" in text

    tiles, links = eval_case()

    def reactions(t, i):
        if t["tile_id"] == "A_1-def-002":
            return [(150, 150, 10.0)]  # seul défaut touché au bon endroit
        return [(500, 500, i / 1000)] if t["status"] == "healthy" else []

    result = evaluate(
        tiles,
        links,
        EVAL_SPLIT,
        eval_scores(tiles, scores),
        EVAL_DECLARATION,
        reactions=eval_points(tiles, reactions),
        boxes=EVAL_BOXES,
    )
    text = build_eval_report(result)
    section = text.split("## Au bon endroit ?")[1].split("\n## ")[0]
    assert "| 5.0 % | 5 / 6 (83.3 %) | 1 / 6 (16.7 %) |" in section
    assert "à 32 px près" in section and "301 réactions prises en compte, 0 ignorées" in section


def test_wording_does_not_claim_more_than_is_known():
    text, _ = report(scores)
    assert "## Mesure principale : défauts retrouvés, tous types confondus" in text
    assert "Tuiles sans annotation signalées" in text
    assert "n'est pas forcément une erreur" in text
    assert "fausse" not in text.lower() and "saine" not in text.lower()


def test_another_main_group_can_be_requested():
    tiles, links = eval_case()
    result = evaluate(
        tiles,
        links,
        EVAL_SPLIT,
        eval_scores(tiles, scores),
        EVAL_DECLARATION,
        main_group="corrosion",
    )
    text = build_eval_report(result)
    assert "## Mesure principale : défauts retrouvés, groupe corrosion" in text
    assert "| 5.0 % | 3 / 4 | 75.0 % | 75.0 % ± 35.4 | 2 | 3 | 0 |" in text
