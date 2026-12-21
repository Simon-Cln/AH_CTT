"""Commande `defects-detect` : zones suspectes d'un scan."""

import argparse
import sys
from pathlib import Path

from . import io
from .detect import MERGE_DISTANCE, MIN_CELLS, detect_scan, load_model


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="defects-detect", description="Signale les zones suspectes d'un scan."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan")
    scan.add_argument("path", help="fichier du scan (raw, bmp, tiff, png, jpg)")
    scan.add_argument("--model-dir", default="data/processed/models/defauts")
    scan.add_argument("--share", type=float, default=0.01, help="part de la pièce à signaler")
    scan.add_argument("--out-dir", default=None)
    scan.add_argument("--raw-dir", default="data/raw", help="données brutes à protéger")
    scan.add_argument("--batch-size", type=int, default=32)
    scan.add_argument(
        "--merge-distance",
        type=int,
        default=MERGE_DISTANCE,
        help="écart maximal, en pixels, entre deux cases d'une même zone",
    )
    scan.add_argument(
        "--min-cells", type=int, default=MIN_CELLS, help="taille minimale d'une zone listée"
    )
    return parser


def load_describer(info: dict):
    """Descripteur du modèle ; demande le groupe de dépendances `ml`."""
    try:
        from .describe import Describer
    except ImportError as e:
        raise io.UsageError(
            f"composants d'apprentissage absents ({e.name}) : lancer « uv sync --group ml » "
            "puis « uv run --group ml defects-detect … »"
        ) from e
    descriptor = info["descriptor"]
    return Describer(descriptor["model"], descriptor["input_size"]).numpy


def cmd_scan(a, describer_factory=load_describer) -> str:
    out_dir = (
        Path(a.out_dir) if a.out_dir else Path("data/processed/detections") / Path(a.path).stem
    )
    io.ensure_outside(a.raw_dir, out_dir)
    if not Path(a.path).is_file():
        raise io.UsageError(f"scan introuvable : {a.path}")
    model = load_model(a.model_dir)
    summary = detect_scan(
        a.path,
        model,
        describer_factory(model["info"]),
        a.share,
        out_dir,
        a.batch_size,
        a.merge_distance,
        a.min_cells,
    )
    for w in summary["warnings"]:
        print(f"attention : {w}", file=sys.stderr)
    return (
        f"scan : {summary['scan']}, zones suspectes listées : {summary['n_zones']} "
        f"(trop petites, non listées : {summary['n_zones_dropped']}), "
        f"{100 * summary['share_flagged']:.2f} % de la pièce signalée ; résultats : {out_dir}"
    )


def main(argv: list[str] | None = None, describer_factory=load_describer) -> int:
    args = _parser().parse_args(argv)
    try:
        print(cmd_scan(args, describer_factory), flush=True)
    except io.UsageError as e:
        print(f"refus : {e}", file=sys.stderr)
        return 2
    except Exception as e:  # toute autre erreur : code 1, message court
        print(f"erreur inattendue ({type(e).__name__}) : {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
