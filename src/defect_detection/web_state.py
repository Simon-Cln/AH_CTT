"""État du serveur d'inspection : scans, analyse en cours, résultats conservés.

Ne dépend pas du serveur web lui-même : tout se teste sans réseau. Les résultats sont écrits
dans `<processed>/web/`, jamais dans les données brutes.
"""

import base64
import math
import threading
from collections.abc import Callable
from pathlib import Path

import numpy as np

from . import io
from .detect import MERGE_DISTANCE, MIN_CELLS, READING, find_zones, load_model, response_map
from .matching import thumbnail
from .pixels import ImageError, open_pixels
from .pyramid import Pyramid, view_array, view_block, view_box


class NotFound(Exception):
    """Scan inconnu."""


class NotAnalysed(Exception):
    """Aucune analyse terminée pour ce scan."""


class ModelMissing(Exception):
    """Le modèle final n'a pas été produit."""


class Job:
    """Une analyse en cours : ses événements, lisibles par plusieurs clients."""

    def __init__(self):
        self.events: list[dict] = []
        self.finished = False
        self._changed = threading.Condition()

    def publish(self, event: dict, final: bool = False) -> None:
        with self._changed:
            self.events.append(event)
            self.finished = self.finished or final
            self._changed.notify_all()

    def stream(self, start: int = 0):
        """Événements à partir de `start`, au fur et à mesure, jusqu'au dernier."""
        index = start
        while True:
            with self._changed:
                while index >= len(self.events) and not self.finished:
                    self._changed.wait(timeout=1.0)
                pending = self.events[index:]
                done = self.finished
            yield from pending
            index += len(pending)
            if done and index >= len(self.events):
                return


class AppState:
    def __init__(
        self,
        raw_dir: str | Path,
        processed_dir: str | Path,
        model_dir: str | Path,
        describer_factory: Callable[[dict], Callable[[np.ndarray], np.ndarray]],
    ):
        self.raw_dir, self.processed = Path(raw_dir), Path(processed_dir)
        self.model_dir = Path(model_dir)
        self.web_dir = self.processed / "web"
        io.ensure_outside(self.raw_dir, self.web_dir)
        self._describer_factory = describer_factory
        self._describe = None
        self._model: dict | None = None
        self._pyramids: dict[str, Pyramid] = {}
        self._jobs: dict[str, Job] = {}
        self._heat: dict[str, tuple[np.ndarray, dict, np.ndarray]] = {}
        self._lock = threading.Lock()
        catalog = io.read_json(io.require(self.processed / "catalog.json", "defects-data catalog"))
        self._scans = {
            a["acquisition_id"]: a for a in catalog["acquisitions"] if a["kind"] == "scan"
        }
        # Annotations de l'annotateur, si le socle de données les a produites.
        noted = self.processed / "annotations.json"
        self._annotations = io.read_json(noted)["acquisitions"] if noted.exists() else {}

    # --- Modèle -----------------------------------------------------------------------

    def model(self) -> dict:
        if self._model is None:
            try:
                self._model = load_model(self.model_dir)
            except io.UsageError as e:
                raise ModelMissing(str(e)) from e
        return self._model

    def model_info(self) -> dict | None:
        try:
            return self.model()["info"]
        except ModelMissing:
            return None

    # --- Scans ------------------------------------------------------------------------

    def _scan(self, scan_id: str) -> dict:
        if scan_id not in self._scans:
            raise NotFound(f"scan inconnu : {scan_id}")
        return self._scans[scan_id]

    def _analysis_dir(self, scan_id: str) -> Path:
        return self.web_dir / "analyses" / scan_id

    def status(self, scan_id: str) -> str:
        job = self._jobs.get(scan_id)
        if job is not None and not job.finished:
            return "en_cours"
        return "analyse" if (self._analysis_dir(scan_id) / "heat.npy").exists() else "nouveau"

    def scans(self) -> list[dict]:
        info = self.model_info()
        trained = set(info["training"]["panels"]) if info else set()
        return [
            {
                "id": scan_id,
                "panel_id": a["panel_id"],
                "name": Path(a["reference"]).name,
                "width": a["width"],
                "height": a["height"],
                "status": self.status(scan_id),
                "seen_in_training": a["panel_id"] in trained,
                "annotated": len(self._annotations.get(scan_id, {}).get("defects", [])),
            }
            for scan_id, a in sorted(self._scans.items())
        ]

    def annotations(self, scan_id: str) -> dict:
        """Formes tracées par l'annotateur sur ce scan, dans le repère d'affichage.

        Le type de défaut n'est pas transmis : le site ne distingue pas les types. Une annotation
        ne vaut que pour son scan ; l'absence de forme ne dit pas que la zone est sans défaut.
        """
        a = self._scan(scan_id)
        rotated = a["height"] > a["width"]
        shapes = []
        for d in self._annotations.get(scan_id, {}).get("defects", []):
            points = [[y, a["width"] - x] if rotated else [x, y] for x, y in d["points"]]
            shapes.append(
                {
                    "id": d["defect_id"],
                    "kind": d["shape_type"],
                    "points": points,
                    "view": view_box(d["bbox"], a["width"], rotated),
                }
            )
        return {"shapes": shapes}

    def pyramid(self, scan_id: str) -> Pyramid:
        a = self._scan(scan_id)
        with self._lock:
            if scan_id not in self._pyramids:
                path = self.raw_dir / a["reference"]
                try:
                    coarse = thumbnail(path, self.processed / "cache")
                except ImageError as e:
                    raise NotFound(f"scan illisible ({e.reason}) : {a['reference']}") from e
                factor = max(1, min(a["width"], a["height"]) // 1024)
                usable = factor & (factor - 1) == 0  # la vue d'ensemble suppose une puissance de 2
                self._pyramids[scan_id] = Pyramid(
                    path,
                    self.web_dir / "pyramid" / scan_id,
                    a["width"],
                    a["height"],
                    coarse if usable else None,
                    factor if usable else 1,
                )
            return self._pyramids[scan_id]

    # --- Analyse ----------------------------------------------------------------------

    def job(self, scan_id: str) -> Job | None:
        self._scan(scan_id)
        return self._jobs.get(scan_id)

    def start_analysis(self, scan_id: str, batch_size: int = 32) -> str:
        """Lance l'analyse si nécessaire. Renvoie l'état : `analyse` ou `en_cours`."""
        a = self._scan(scan_id)
        model = self.model()
        with self._lock:
            state = self.status(scan_id)
            if state != "nouveau":
                return state
            if any(not j.finished for j in self._jobs.values()):
                raise RuntimeError("une analyse est déjà en cours : attendre qu'elle se termine")
            job = self._jobs[scan_id] = Job()
        thread = threading.Thread(
            target=self._run, args=(scan_id, a, model, job, batch_size), daemon=True
        )
        thread.start()
        return "en_cours"

    def _run(self, scan_id: str, a: dict, model: dict, job: Job, batch_size: int) -> None:
        try:
            info = model["info"]
            if self._describe is None:
                job.publish({"type": "prepare"})
                self._describe = self._describer_factory(info)
            pixels = open_pixels(self.raw_dir / a["reference"])
            rotated = a["height"] > a["width"]
            started = False

            def on_batch(batch: dict) -> None:
                nonlocal started
                if not started:
                    started = True
                    job.publish(
                        {
                            "type": "start",
                            "rows": batch["cols"] if rotated else batch["rows"],
                            "cols": batch["rows"] if rotated else batch["cols"],
                            "cell": batch["cell"],
                            "cells": batch["cells"],
                            "total": batch["total"],
                        }
                    )
                # Les blocs sont envoyés dans le repère d'affichage, rognés à la carte.
                blocks = [
                    view_block(
                        i,
                        j,
                        v[: batch["rows"] - i, : batch["cols"] - j],
                        batch["cols"],
                        rotated,
                    )
                    for i, j, v in batch["tiles"]
                ]
                job.publish(
                    {
                        "type": "batch",
                        "done": batch["done"],
                        "total": batch["total"],
                        "tiles": [[int(i), int(j), v.shape[0], v.shape[1]] for i, j, v in blocks],
                        "data": base64.b64encode(
                            b"".join(
                                np.ascontiguousarray(v, dtype="<f4").tobytes() for _, _, v in blocks
                            )
                        ).decode("ascii"),
                    }
                )

            heat, cell = response_map(
                pixels,
                self._describe,
                model["w"],
                model["b"],
                info["tile_size"],
                info["overlap"],
                batch_size,
                on_batch,
            )
            warnings = []
            if a["panel_id"] in info["training"]["panels"]:
                warnings.append(
                    f"Le panneau {a['panel_id']} a servi à l'apprentissage du modèle : le résultat "
                    "y est optimiste."
                )
            part_cells = int(np.isfinite(heat).sum())
            if part_cells == 0:
                warnings.append("Aucune pièce visible dans ce scan : rien à signaler.")
            target = self._analysis_dir(scan_id)
            target.mkdir(parents=True, exist_ok=True)
            np.save(target / "heat.partiel.npy", heat.astype(np.float32))
            io.write_json(
                target / "meta.json",
                {
                    "cell_px": cell,
                    "rows": int(heat.shape[0]),
                    "cols": int(heat.shape[1]),
                    "part_cells": part_cells,
                    "model": info,
                    "warnings": warnings,
                    "reading": reading(info),
                },
            )
            (target / "heat.partiel.npy").rename(target / "heat.npy")  # l'analyse existe ici
            job.publish({"type": "done"}, final=True)
        except Exception as e:  # l'erreur est dite au client, l'analyse pourra être relancée
            job.publish({"type": "error", "message": f"{type(e).__name__} : {e}"}, final=True)
            with self._lock:
                self._jobs.pop(scan_id, None)

    # --- Résultats --------------------------------------------------------------------

    def heat(self, scan_id: str) -> tuple[np.ndarray, dict, np.ndarray]:
        """(carte de réponse, informations, valeurs sur la pièce triées par ordre décroissant)."""
        self._scan(scan_id)
        with self._lock:
            if scan_id not in self._heat:
                target = self._analysis_dir(scan_id)
                if not (target / "heat.npy").exists():
                    raise NotAnalysed(f"aucune analyse pour le scan {scan_id}")
                heat = np.load(target / "heat.npy")
                ordered = np.sort(heat[np.isfinite(heat)])[::-1]
                if len(self._heat) >= 3:  # on ne garde que quelques cartes en mémoire
                    self._heat.pop(next(iter(self._heat)))
                self._heat[scan_id] = (heat, io.read_json(target / "meta.json"), ordered)
            return self._heat[scan_id]

    def view_heat(self, scan_id: str) -> tuple[np.ndarray, dict]:
        """Carte de réponse dans le repère d'affichage."""
        heat, meta, _ = self.heat(scan_id)
        a = self._scan(scan_id)
        return view_array(heat, a["height"] > a["width"]), meta

    def result(
        self,
        scan_id: str,
        share: float,
        merge_distance: int = MERGE_DISTANCE,
        min_cells: int = MIN_CELLS,
    ) -> dict:
        """Seuil et zones pour un réglage, à partir de la carte conservée."""
        if isinstance(share, bool) or not isinstance(share, (int, float)) or not 0 < share <= 1:
            raise ValueError("la part de surface à signaler doit être dans ]0, 1]")
        if (
            isinstance(merge_distance, bool)
            or not isinstance(merge_distance, int)
            or merge_distance < 0
        ):
            raise ValueError("la distance de regroupement doit être un entier positif ou nul")
        if isinstance(min_cells, bool) or not isinstance(min_cells, int) or min_cells < 1:
            raise ValueError("la taille minimale d'une zone doit être un entier d'au moins 1 case")
        heat, meta, ordered = self.heat(scan_id)
        a = self._scan(scan_id)
        cut, flagged = fast_threshold(ordered, share)
        zones, dropped = find_zones(
            heat, cut, meta["cell_px"], a["width"], a["height"], merge_distance, min_cells
        )
        rotated = a["height"] > a["width"]
        for z in zones:  # même zone, dans le repère d'affichage (pièce couchée)
            z["view"] = view_box([z["x0"], z["y0"], z["x1"], z["y1"]], a["width"], rotated)
        return {
            "share_requested": share,
            "share_flagged": round(flagged / len(ordered), 6) if len(ordered) else 0.0,
            "threshold": None if cut is None or not math.isfinite(cut) else round(cut, 6),
            "everything": cut is not None and not math.isfinite(cut),
            "flagged_cells": flagged,
            "part_cells": len(ordered),
            "n_zones": len(zones),
            "merge_distance_px": merge_distance,
            "min_cells": min_cells,
            **dropped,
            "zones": zones,
            "warnings": meta["warnings"],
            "reading": meta["reading"],
        }


def reading(info: dict) -> list[str]:
    """Mises en garde à afficher avec tout résultat."""
    lines = list(READING)
    cv = info.get("cross_validation")
    if cv:
        lines.append(
            f"Performance mesurée sur des panneaux que le modèle n'avait pas vus, pour 5 % de "
            f"tuiles sans annotation signalées : {cv['per_tile']} défauts connus retrouvés par "
            f"tuile, {cv['localized']} au bon endroit."
        )
    return lines


def fast_threshold(ordered: np.ndarray, share: float) -> tuple[float | None, int]:
    """Comme `detect.threshold_for_share`, à partir des valeurs déjà triées (décroissantes)."""
    allowed = min(len(ordered), math.floor(share * len(ordered) + 1e-9))
    if allowed <= 0:
        return None, 0
    if allowed >= len(ordered):
        return -math.inf, len(ordered)
    cut = float(ordered[allowed])
    flagged = int(np.searchsorted(-ordered, -cut, side="left"))  # valeurs strictement au-dessus
    return cut, flagged
