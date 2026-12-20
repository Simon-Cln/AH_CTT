"""Catalogue : panneaux, acquisitions, images, fichiers écartés."""

import re
from pathlib import Path

from .matching import THUMB_SHORT, match, thumbnail
from .pixels import ImageError, image_format, image_size

PANEL_RE = re.compile(r"^([A-Z]\d?_\d+)")
FORMAT_RANK = {"raw": 0, "bmp": 1, "tiff": 2, "png": 3, "jpg": 4}
CALIBRATION_MARK = "measuringtape"


def panel_id(name: str) -> str | None:
    """Identifiant de panneau déduit du nom de fichier (`C_1`, `F_3`, `T1_1`)."""
    m = PANEL_RE.match(Path(name).stem)
    return m.group(1) if m else None


def linearize_gamma(thumb):
    """Annule la correction gamma 2 des variantes `gamma` avant comparaison.

    Mesuré sur les données : le score d'une variante gamma contre son scan passe ainsi
    d'environ 0,88 à 1,00, alors que deux scans différents restent sous 0,80.
    """
    return 255.0 * (thumb / 255.0) ** 2


def _preference(img: dict) -> tuple:
    """Ordre de préférence pour l'image de référence : non-gamma, puis format, puis chemin."""
    return (img["gamma"], FORMAT_RANK[img["format"]], img["path"])


def build_catalog(
    raw_dir: str | Path,
    cache_dir: str | Path | None = None,
    match_threshold: float = 0.90,
    match_margin: float = 0.05,
    thumb_short: int = THUMB_SHORT,
) -> dict:
    raw_dir = Path(raw_dir)
    files = sorted(p.relative_to(raw_dir).as_posix() for p in raw_dir.rglob("*") if p.is_file())

    discarded: list[dict] = []
    annotation_files: list[str] = []
    by_panel: dict[str, list[dict]] = {}

    for rel in files:
        name = Path(rel).name
        if name.lower().endswith(".json"):
            annotation_files.append(rel)
            continue
        fmt = image_format(rel)
        if fmt is None:
            discarded.append({"path": rel, "reason": "format_non_gere"})
            continue
        pid = panel_id(name)
        if pid is None:
            discarded.append({"path": rel, "reason": "nom_non_reconnu"})
            continue
        try:
            w, h = image_size(raw_dir / rel)
        except ImageError as e:
            discarded.append({"path": rel, "reason": e.reason})
            continue
        by_panel.setdefault(pid, []).append(
            {
                "path": rel,
                "format": fmt,
                "width": w,
                "height": h,
                "lossless": fmt != "jpg",
                "gamma": "gamma" in name.lower(),
                "calibration": CALIBRATION_MARK in name.lower(),
            }
        )

    panels, acquisitions = [], []
    for pid in sorted(by_panel):
        groups: list[dict] = []  # {"images": [...], "thumb": ndarray | None, "kind": str}
        for img in sorted(by_panel[pid], key=_preference):
            calibration = img.pop("calibration")
            if calibration:
                img.update(orientation="id", match_score=1.0)
                groups.append({"images": [img], "thumb": None, "kind": "calibration"})
                continue
            try:
                thumb = thumbnail(raw_dir / img["path"], cache_dir, thumb_short)
            except ImageError as e:
                discarded.append({"path": img["path"], "reason": e.reason})
                continue
            if img["gamma"]:
                thumb = linearize_gamma(thumb)
            best = None
            for g in groups:
                if g["kind"] != "scan":
                    continue
                ok, op, score = match(g["thumb"], thumb, match_threshold, match_margin)
                if ok and (best is None or score > best[2]):
                    best = (g, op, score)
            if best is None:
                img.update(orientation="id", match_score=1.0)
                groups.append({"images": [img], "thumb": thumb, "kind": "scan"})
            else:
                g, op, score = best
                img.update(orientation=op, match_score=round(score, 4))
                g["images"].append(img)

        groups.sort(key=lambda g: g["images"][0]["path"])
        ids = []
        for n, g in enumerate(groups, start=1):
            ref = g["images"][0]
            flags = []
            if not ref["lossless"]:
                flags.append("reference_avec_perte")
            if ref["gamma"]:
                flags.append("reference_gamma")
            acq_id = f"{pid}-{n:02d}"
            ids.append(acq_id)
            acquisitions.append(
                {
                    "acquisition_id": acq_id,
                    "panel_id": pid,
                    "reference": ref["path"],
                    "width": ref["width"],
                    "height": ref["height"],
                    "kind": g["kind"],
                    "flags": flags,
                    "images": sorted(g["images"], key=lambda i: i["path"]),
                }
            )
        if ids:
            panels.append({"panel_id": pid, "acquisitions": ids})

    return {
        "params": {
            "match_threshold": match_threshold,
            "match_margin": match_margin,
            "thumb_short": thumb_short,
        },
        "panels": panels,
        "acquisitions": acquisitions,
        "annotation_files": annotation_files,
        "discarded": sorted(discarded, key=lambda d: d["path"]),
    }


def image_index(catalog: dict) -> dict[str, tuple[dict, dict]]:
    """Chemin d'image -> (acquisition, image)."""
    return {img["path"]: (acq, img) for acq in catalog["acquisitions"] for img in acq["images"]}
