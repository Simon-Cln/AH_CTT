"""Commande `defects-data` : une sous-commande par étape du socle de données."""

import argparse
import sys
from pathlib import Path

from . import io
from .annotations import build_annotations
from .catalog import build_catalog
from .preview import write_previews
from .report import build_report
from .splits import corrosion_per_panel, current_split, make_split, write_split
from .tiling import LINK_HEADER, TILE_HEADER, build_tiles

STEPS = ["catalog", "annotations", "tiles", "split", "report"]


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--raw-dir", default="data/raw", help="données brutes (lecture seule)")
    common.add_argument("--out-dir", default="data/processed", help="produits")
    common.add_argument("--splits-dir", default="splits", help="découpages versionnés")
    common.add_argument("--match-threshold", type=float, default=0.90)
    common.add_argument("--match-margin", type=float, default=0.05)
    common.add_argument("--tile-size", type=int, default=1024)
    common.add_argument("--overlap", type=int, default=256)
    common.add_argument("--bg-level", type=int, default=16)
    common.add_argument("--min-fg-fraction", type=float, default=0.05)
    common.add_argument("--folds", type=int, default=5)

    parser = argparse.ArgumentParser(
        prog="defects-data", description="Socle de données pour la détection de défauts."
    )
    sub = parser.add_subparsers(dest="step", required=True)
    for step in [*STEPS, "all"]:
        sub.add_parser(step, parents=[common])
    preview = sub.add_parser("preview", parents=[common])
    preview.add_argument("--acquisition", required=True)
    preview.add_argument("--out", default=None, help="défaut : <out-dir>/preview")
    preview.add_argument("--max", type=int, default=12)
    return parser


def step_catalog(a) -> str:
    out = Path(a.out_dir)
    catalog = build_catalog(a.raw_dir, out / "cache", a.match_threshold, a.match_margin)
    io.write_json(out / "catalog.json", catalog)
    scans = sum(q["kind"] == "scan" for q in catalog["acquisitions"])
    return (
        f"catalog : {len(catalog['panels'])} panneaux, {scans} acquisitions, "
        f"{sum(len(q['images']) for q in catalog['acquisitions'])} images, "
        f"{len(catalog['discarded'])} fichiers écartés"
    )


def step_annotations(a) -> str:
    out = Path(a.out_dir)
    catalog = io.read_json(io.require(out / "catalog.json", "catalog"))
    annotations = build_annotations(a.raw_dir, catalog)
    io.write_json(out / "annotations.json", annotations)
    acqs = annotations["acquisitions"].values()
    return (
        f"annotations : {sum(len(q['defects']) for q in acqs)} défauts sur "
        f"{sum(bool(q['defects']) for q in acqs)} acquisitions, "
        f"{len(annotations['discarded'])} fichiers écartés"
    )


def step_tiles(a) -> str:
    out = Path(a.out_dir)
    catalog = io.read_json(io.require(out / "catalog.json", "catalog"))
    annotations = io.read_json(io.require(out / "annotations.json", "annotations"))
    try:
        tiles, links = build_tiles(
            a.raw_dir, catalog, annotations, a.tile_size, a.overlap, a.bg_level, a.min_fg_fraction
        )
    except ValueError as e:
        raise io.UsageError(str(e)) from e
    io.write_csv(out / "tiles.csv", TILE_HEADER, tiles)
    io.write_csv(out / "tile_defects.csv", LINK_HEADER, links)
    io.write_json(
        out / "tiles.meta.json",
        {
            "tile_size": a.tile_size,
            "overlap": a.overlap,
            "bg_level": a.bg_level,
            "min_fg_fraction": a.min_fg_fraction,
        },
    )
    return f"tiles : {len(tiles)} tuiles, {len(links)} liens tuile-défaut"


def step_split(a) -> str:
    out = Path(a.out_dir)
    catalog = io.read_json(io.require(out / "catalog.json", "catalog"))
    annotations = io.read_json(io.require(out / "annotations.json", "annotations"))
    split = make_split(corrosion_per_panel(catalog, annotations), a.folds)
    path = write_split(a.splits_dir, split)
    return (
        f"split : {path.name}, {split['n_folds']} lots, corrosion par lot "
        f"{split['corrosion_per_fold']}, {len(split['warnings'])} avertissements"
    )


def step_report(a) -> str:
    out = Path(a.out_dir)
    catalog = io.read_json(io.require(out / "catalog.json", "catalog"))
    annotations = io.read_json(io.require(out / "annotations.json", "annotations"))
    tiles = io.read_csv(io.require(out / "tiles.csv", "tiles"))
    params = io.read_json(io.require(out / "tiles.meta.json", "tiles"))
    io.require(Path(a.splits_dir) / "current.json", "split")
    split = current_split(a.splits_dir)
    text = build_report(catalog, annotations, tiles, split, params)
    (out / "report.md").write_text(text, encoding="utf-8")
    return f"report : {out / 'report.md'}"


def step_preview(a) -> str:
    out = Path(a.out_dir)
    target = Path(a.out) if a.out else out / "preview"
    io.ensure_outside(a.raw_dir, target)
    catalog = io.read_json(io.require(out / "catalog.json", "catalog"))
    annotations = io.read_json(io.require(out / "annotations.json", "annotations"))
    acq = next((q for q in catalog["acquisitions"] if q["acquisition_id"] == a.acquisition), None)
    if acq is None or a.acquisition not in annotations["acquisitions"]:
        raise io.UsageError(f"acquisition inconnue ou sans scan : {a.acquisition}")
    defects = annotations["acquisitions"][a.acquisition]["defects"]
    written = write_previews(a.raw_dir, acq, defects, target / a.acquisition, a.max)
    return f"preview : {len(written)} vignettes dans {target / a.acquisition}"


RUN = {
    "catalog": step_catalog,
    "annotations": step_annotations,
    "tiles": step_tiles,
    "split": step_split,
    "report": step_report,
    "preview": step_preview,
}


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if not Path(args.raw_dir).is_dir():
            raise io.UsageError(f"données brutes introuvables : {args.raw_dir}")
        io.ensure_outside(args.raw_dir, args.out_dir, args.splits_dir)
        for step in STEPS if args.step == "all" else [args.step]:
            print(RUN[step](args), flush=True)
    except io.UsageError as e:
        print(f"erreur : {e}", file=sys.stderr)
        return 2
    except Exception as e:  # toute autre erreur : code 1, message court
        print(f"erreur inattendue ({type(e).__name__}) : {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
