"""Découpage en lots par panneau entier, déterministe et jamais écrasé."""

import hashlib
import json
from pathlib import Path

from .io import UsageError, read_json, write_json

CORROSION_LABELS = {"corrosion", "pit_corrosion"}


def corrosion_per_panel(catalog: dict, annotations: dict) -> dict[str, int]:
    """Nombre de défauts de corrosion par panneau (panneaux ayant au moins un scan)."""
    counts: dict[str, int] = {}
    for acq in catalog["acquisitions"]:
        if acq["kind"] != "scan":
            continue
        defects = annotations["acquisitions"][acq["acquisition_id"]]["defects"]
        n = sum(d["label"] in CORROSION_LABELS for d in defects)
        counts[acq["panel_id"]] = counts.get(acq["panel_id"], 0) + n
    return counts


def make_split(corrosion: dict[str, int], n_folds: int) -> dict:
    """Affectation gloutonne : panneaux les plus corrodés d'abord, vers le lot le moins chargé."""
    if n_folds < 2:
        raise UsageError("il faut au moins 2 lots")
    if n_folds > len(corrosion):
        raise UsageError(
            f"{n_folds} lots demandés pour {len(corrosion)} panneaux : réduire --folds"
        )
    load = [0] * n_folds
    size = [0] * n_folds
    folds: dict[str, int] = {}
    for pid in sorted(corrosion, key=lambda p: (-corrosion[p], p)):
        k = min(range(n_folds), key=lambda i: (load[i], size[i], i))
        folds[pid] = k
        load[k] += corrosion[pid]
        size[k] += 1
    canonical = json.dumps({"n_folds": n_folds, "folds": folds}, sort_keys=True)
    return {
        "split_id": hashlib.sha256(canonical.encode()).hexdigest()[:12],
        "n_folds": n_folds,
        "folds": dict(sorted(folds.items())),
        "corrosion_per_fold": load,
        "warnings": [f"lot {i} sans corrosion" for i in range(n_folds) if load[i] == 0],
    }


def write_split(splits_dir: str | Path, split: dict) -> Path:
    """Écrit le découpage sans jamais écraser un fichier existant, et le désigne comme courant."""
    splits_dir = Path(splits_dir)
    path = splits_dir / f"split-{split['split_id']}.json"
    if path.exists():
        if read_json(path) != split:
            raise RuntimeError(f"{path} existe avec un autre contenu : identifiant en collision")
    else:
        write_json(path, split)
    write_json(splits_dir / "current.json", {"split_id": split["split_id"]})
    return path


def current_split(splits_dir: str | Path) -> dict:
    splits_dir = Path(splits_dir)
    current = read_json(splits_dir / "current.json")
    return read_json(splits_dir / f"split-{current['split_id']}.json")
