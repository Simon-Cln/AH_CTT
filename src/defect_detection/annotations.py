"""Annotations X-AnyLabeling ramenées au repère de l'image de référence de chaque acquisition."""

import json
from pathlib import Path

from .catalog import image_index
from .orientation import apply_points, out_size

SHAPE_TYPES = {"rectangle", "polygon", "linestrip"}


def _load(raw_dir: Path, rel: str) -> dict | None:
    try:
        data = json.loads((raw_dir / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("shapes"), list) else None


def _signature(shapes: list[dict]) -> list:
    """Contenu comparable d'un jeu de formes (pour détecter deux jeux différents)."""
    return [
        (s.get("label"), s.get("shape_type"), [[round(x, 2), round(y, 2)] for x, y in s["points"]])
        for s in shapes
    ]


def _corners(points: list) -> list:
    """Un rectangle donné par 2 points opposés devient ses 4 coins."""
    if len(points) != 2:
        return points
    (x0, y0), (x1, y1) = points
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]


def build_annotations(raw_dir: str | Path, catalog: dict) -> dict:
    raw_dir = Path(raw_dir)
    index = image_index(catalog)
    discarded: list[dict] = []
    candidates: dict[str, list[dict]] = {}

    for rel in catalog["annotation_files"]:
        data = _load(raw_dir, rel)
        if data is None:
            discarded.append({"path": rel, "reason": "illisible"})
            continue
        image_rel = (Path(rel).parent / str(data.get("imagePath", ""))).as_posix()
        if image_rel not in index:
            discarded.append({"path": rel, "reason": "image_annotee_absente"})
            continue
        acq, img = index[image_rel]
        declared = (data.get("imageWidth"), data.get("imageHeight"))
        if None not in declared and declared != (img["width"], img["height"]):
            discarded.append({"path": rel, "reason": "repere_a_verifier"})
            continue
        shapes = [s for s in data["shapes"] if s.get("points")]
        candidates.setdefault(acq["acquisition_id"], []).append(
            {"path": rel, "image": img, "shapes": shapes}
        )

    result = {}
    for acq in catalog["acquisitions"]:
        if acq["kind"] != "scan":
            continue
        acq_id = acq["acquisition_id"]
        cands = candidates.get(acq_id, [])
        if not cands:
            result[acq_id] = {
                "flags": ["non_annotee"],
                "main_source": None,
                "secondary_sources": [],
                "defects": [],
            }
            continue
        # Jeu principal : le plus riche ; à égalité, le dossier de ré-annotation, puis le chemin.
        cands.sort(
            key=lambda c: (
                -len(c["shapes"]),
                0 if "experimentation" in Path(c["path"]).parts else 1,
                c["path"],
            )
        )
        main, others = cands[0], cands[1:]
        differs = any(_signature(o["shapes"]) != _signature(main["shapes"]) for o in others)
        # Deux fichiers peuvent décrire les mêmes formes sur deux orientations : on compare
        # alors dans le repère de référence.
        if differs:
            ref_sig = _reference_signature(main, acq)
            differs = any(_reference_signature(o, acq) != ref_sig for o in others)

        defects = []
        for n, (label, shape_type, pts, clipped) in enumerate(_to_reference(main, acq), start=1):
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            defects.append(
                {
                    "defect_id": f"{acq_id}-d{n:03d}",
                    "acquisition_id": acq_id,
                    "label": label,
                    "shape_type": shape_type,
                    "points": pts,
                    "bbox": [min(xs), min(ys), max(xs), max(ys)],
                    "source": main["path"],
                    "clipped": clipped,
                }
            )
        result[acq_id] = {
            "flags": ["annotation_incomplete_possible"] if differs else [],
            "main_source": main["path"],
            "secondary_sources": [
                {"path": o["path"], "n_shapes": len(o["shapes"])} for o in others
            ],
            "defects": defects,
        }

    return {"acquisitions": result, "discarded": sorted(discarded, key=lambda d: d["path"])}


def _to_reference(cand: dict, acq: dict) -> list[tuple[str, str, list, bool]]:
    """Formes d'un fichier dans le repère de référence : (classe, nature, points, rogné)."""
    img = cand["image"]
    w, h = img["width"], img["height"]
    ref_w, ref_h = out_size(img["orientation"], w, h)
    ref_w, ref_h = min(ref_w, acq["width"]), min(ref_h, acq["height"])
    out = []
    for s in cand["shapes"]:
        shape_type = s.get("shape_type")
        if shape_type not in SHAPE_TYPES:
            shape_type = "polygon" if len(s["points"]) > 2 else "linestrip"
        pts = _corners(s["points"]) if shape_type == "rectangle" else s["points"]
        moved = apply_points(pts, img["orientation"], w, h)
        clipped = False
        final = []
        for x, y in moved:
            cx, cy = min(max(x, 0.0), float(ref_w)), min(max(y, 0.0), float(ref_h))
            clipped = clipped or cx != x or cy != y
            final.append([round(cx, 2), round(cy, 2)])
        out.append((str(s.get("label")), shape_type, final, clipped))
    return out


def _reference_signature(cand: dict, acq: dict) -> list:
    return sorted(
        (label, shape_type, sorted(map(tuple, pts)))
        for label, shape_type, pts, _ in _to_reference(cand, acq)
    )
