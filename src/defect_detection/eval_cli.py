"""Commande `defects-eval` : produire une référence, évaluer des scores."""

import argparse
import json
import sys
from pathlib import Path

from . import io
from .baselines import PIXEL_PARAMS, make_declaration, pixel_scores, random_scores
from .eval_report import build_eval_report
from .evaluation import ALL, DEFAULT_FA_RATES, MIN_HEALTHY, TOLERANCE, evaluate
from .splits import current_split


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--raw-dir", default="data/raw")
    common.add_argument("--out-dir", default="data/processed")
    common.add_argument("--splits-dir", default="splits")
    parser = argparse.ArgumentParser(
        prog="defects-eval", description="Protocole d'évaluation de la détection de défauts."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    baseline = sub.add_parser("baseline", parents=[common])
    baseline.add_argument("--method", required=True, choices=["random", "pixels"])
    baseline.add_argument("--seed", type=int, default=0)
    run = sub.add_parser("run", parents=[common])
    run.add_argument("--scores", required=True)
    run.add_argument("--declaration", required=True)
    run.add_argument("--fa-rates", type=float, nargs="+", default=DEFAULT_FA_RATES)
    run.add_argument("--min-healthy", type=int, default=MIN_HEALTHY)
    run.add_argument("--points", default=None, help="CSV des réactions (tile_id,x,y,score)")
    run.add_argument("--tolerance", type=float, default=TOLERANCE)
    run.add_argument("--main-group", default=ALL, help="groupe de la mesure principale")
    run.add_argument("--force", action="store_true")
    return parser


def _split(args) -> dict:
    io.require(Path(args.splits_dir) / "current.json", "defects-data split")
    return current_split(args.splits_dir)


def cmd_baseline(a) -> str:
    out = Path(a.out_dir)
    tiles = io.read_csv(io.require(out / "tiles.csv", "defects-data tiles"))
    split = _split(a)
    if a.method == "random":
        scores, params = random_scores(tiles, a.seed), {}
    else:
        catalog = io.read_json(io.require(out / "catalog.json", "defects-data catalog"))
        scores, params = pixel_scores(a.raw_dir, catalog, tiles), PIXEL_PARAMS
    target = out / "predictions" / a.method
    io.write_csv(target / "scores.csv", ["tile_id", "score"], [list(s) for s in scores])
    io.write_json(
        target / "declaration.json", make_declaration(a.method, params, a.seed, split["split_id"])
    )
    return f"baseline : {a.method}, {len(scores)} scores dans {target}"


def cmd_run(a) -> str:
    out = Path(a.out_dir)
    tiles = io.read_csv(io.require(out / "tiles.csv", "defects-data tiles"))
    links = io.read_csv(io.require(out / "tile_defects.csv", "defects-data tiles"))
    split = _split(a)
    for path in (a.scores, a.declaration, *([a.points] if a.points else [])):
        if not Path(path).is_file():
            raise io.UsageError(f"fichier introuvable : {path}")
    try:
        declaration = json.loads(Path(a.declaration).read_text(encoding="utf-8"))
    except ValueError as e:
        raise io.UsageError(f"déclaration illisible : {e}") from e
    rows = io.read_csv(a.scores)
    if rows and not {"tile_id", "score"} <= set(rows[0]):
        raise io.UsageError("scores : colonnes « tile_id » et « score » attendues")

    reactions, boxes = None, None
    if a.points:
        annotations = io.read_json(io.require(out / "annotations.json", "defects-data annotations"))
        boxes = {
            d["defect_id"]: d["bbox"]
            for q in annotations["acquisitions"].values()
            for d in q["defects"]
        }
        reactions = io.read_csv(a.points)
        if reactions and not {"tile_id", "x", "y", "score"} <= set(reactions[0]):
            raise io.UsageError(
                "réactions : colonnes « tile_id », « x », « y », « score » attendues"
            )

    # refuse ou calcule
    result = evaluate(
        tiles,
        links,
        split,
        rows,
        declaration,
        a.fa_rates,
        a.min_healthy,
        reactions,
        boxes,
        a.tolerance,
        a.main_group,
    )

    target = out / "evaluations" / f"{declaration['method']}-{split['split_id']}"
    text = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    existing = target / "results.json"
    if existing.exists() and existing.read_text(encoding="utf-8") != text and not a.force:
        raise io.UsageError(
            f"{existing} existe avec un autre contenu : relancer avec --force pour le remplacer"
        )
    target.mkdir(parents=True, exist_ok=True)
    existing.write_text(text, encoding="utf-8")
    (target / "report.md").write_text(build_eval_report(result), encoding="utf-8")

    def parts(block: list[dict]) -> str:
        return ", ".join(
            f"{100 * m['recall']:.1f} % pour {100 * m['fa_rate']:g} % de tuiles sans annotation "
            f"signalées ({m['found']}/{m['n_defects']})"
            for m in block
            if m["recall"] is not None
        )

    summary = parts(result["main"]) or "aucun défaut mesurable"
    if result["localized"]:
        local = parts(result["localized"]["main"]) or "non mesurable"
        summary = f"par tuile {summary} ; au bon endroit {local}"
    what = "défauts retrouvés" if a.main_group == ALL else f"défauts « {a.main_group} » retrouvés"
    return (
        f"run : {declaration['method']} sur {split['split_id']}, {what} : {summary} ; "
        f"{result['excluded']['n_defects'][a.main_group]} défauts écartés ; "
        f"rapport : {target / 'report.md'}"
    )


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if not Path(args.raw_dir).is_dir():
            raise io.UsageError(f"données brutes introuvables : {args.raw_dir}")
        io.ensure_outside(args.raw_dir, args.out_dir, args.splits_dir)
        print({"baseline": cmd_baseline, "run": cmd_run}[args.command](args), flush=True)
    except io.UsageError as e:
        print(f"refus : {e}", file=sys.stderr)
        return 2
    except Exception as e:  # toute autre erreur : code 1, message court
        print(f"erreur inattendue ({type(e).__name__}) : {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
