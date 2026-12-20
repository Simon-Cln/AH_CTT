"""Écriture déterministe des produits et garde-fou sur les données brutes."""

import csv
import json
from pathlib import Path


class UsageError(Exception):
    """Mauvais usage de la commande (code de sortie 2)."""


def ensure_outside(raw_dir: str | Path, *out_dirs: str | Path) -> None:
    """Refuse tout dossier de sortie situé dans les données brutes (ou égal à elles)."""
    raw = Path(raw_dir).resolve()
    for d in out_dirs:
        out = Path(d).resolve()
        if out == raw or raw in out.parents:
            raise UsageError(f"le dossier de sortie {d} est dans les données brutes {raw_dir}")


def write_json(path: str | Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


def read_json(path: str | Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_csv(path: str | Path, header: list[str], rows: list[list]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def read_csv(path: str | Path) -> list[dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def require(path: str | Path, step: str) -> Path:
    """Vérifie qu'un produit d'une étape précédente existe."""
    path = Path(path)
    if not path.exists():
        raise UsageError(f"{path} est absent : lancer d'abord l'étape « {step} »")
    return path
