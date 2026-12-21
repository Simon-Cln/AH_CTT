from conftest import EVAL_DECLARATION, EVAL_SPLIT, eval_case, eval_scores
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
    assert "| 5.0 % | 3 / 4 | 75.0 % | 75.0 % ± 35.4 | 2 | 3 | 0 |" in head
    assert "scan par scan" in head and "par acquisition" in head


def test_every_fold_row_gives_counts():
    text, result = report(scores)
    section = text.split("## Par lot")[1].split("\n## ")[0]
    rows = [line for line in section.splitlines() if line.startswith("| ")][1:]
    assert len(rows) == 2 * len(result["protocol"]["fa_rates"])
    assert "| 1 | B_1, B_2 | 5.0 % | 1 / 2 | 50.0 % | 200 | 10 (5.0 %) |" in section


def test_other_sections_are_present():
    text, _ = report(scores)
    for needle in (
        "## Corrosion par panneau",
        "| B_2 | 1 | 5.0 % | 0 / 1 | 0.0 % |",
        "## Toutes les classes",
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
    assert "| 5.0 % | 3 / 4 | 75.0 % | 75.0 % ± 35.4 | 2 | 3 | 1 |" in text
    assert "| A_1-02 | 0 | 0 | 1 | non mesurable | non mesurable | — |" in text
    assert "| A_1-02 | 0 | 1 |" in text and "Par classe : 1 corrosion." in text
