"""Serveur local d'inspection : API et site, sur `127.0.0.1` uniquement.

Demande le groupe de dépendances `web` (et `ml` pour lancer une analyse).
"""

import argparse
import json
import sys
import threading
import webbrowser
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import io
from .detect import MERGE_DISTANCE, MIN_CELLS
from .web_state import AppState, ModelMissing, NotAnalysed, NotFound

HOST = "127.0.0.1"  # jamais d'écoute sur le réseau


class _Site(StaticFiles):
    """Le site construit. La page d'entrée n'est jamais gardée en mémoire par le navigateur :
    après une reconstruction, un simple rechargement montre la nouvelle version."""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if path in (".", "", "index.html"):
            response.headers["Cache-Control"] = "no-cache"
        return response


def create_app(state: AppState, site_dir: str | Path | None = None) -> FastAPI:
    app = FastAPI(title="Inspection des scans", docs_url=None, redoc_url=None, openapi_url=None)

    @app.exception_handler(NotFound)
    def _not_found(_, e: NotFound):
        return JSONResponse({"detail": str(e)}, status_code=404)

    @app.exception_handler(NotAnalysed)
    def _not_analysed(_, e: NotAnalysed):
        return JSONResponse({"detail": str(e)}, status_code=409)

    @app.exception_handler(ModelMissing)
    def _model_missing(_, e: ModelMissing):
        return JSONResponse({"detail": str(e)}, status_code=503)

    @app.get("/api/scans")
    def scans():
        return {"scans": state.scans(), "model": state.model_info()}

    @app.get("/api/scans/{scan_id}/image")
    def image(scan_id: str):
        pyramid = state.pyramid(scan_id)
        threading.Thread(target=pyramid.build, daemon=True).start()  # prépare les niveaux fins
        return pyramid.describe()

    @app.get("/api/scans/{scan_id}/tiles/{level}/{col}_{row}.jpg")
    def tile(scan_id: str, level: int, col: int, row: int):
        data = state.pyramid(scan_id).tile(level, col, row)
        if data is None:
            raise HTTPException(404, "morceau d'image inexistant")
        return Response(data, media_type="image/jpeg", headers={"Cache-Control": "max-age=3600"})

    @app.get("/api/scans/{scan_id}/overview.jpg")
    def overview(scan_id: str):
        return Response(
            state.pyramid(scan_id).overview(),
            media_type="image/jpeg",
            headers={"Cache-Control": "max-age=3600"},
        )

    @app.get("/api/scans/{scan_id}/crop.jpg")
    def crop(
        scan_id: str,
        x0: int = Query(ge=0),
        y0: int = Query(ge=0),
        x1: int = Query(ge=1),
        y1: int = Query(ge=1),
        side: int = Query(240, ge=16, le=1024),
    ):
        data = state.pyramid(scan_id).crop([x0, y0, x1, y1], side)
        if data is None:
            raise HTTPException(422, "extrait vide")
        return Response(data, media_type="image/jpeg", headers={"Cache-Control": "max-age=3600"})

    @app.post("/api/scans/{scan_id}/analysis")
    def analyse(scan_id: str):
        try:
            return {"status": state.start_analysis(scan_id)}
        except RuntimeError as e:
            raise HTTPException(409, str(e)) from e

    @app.get("/api/scans/{scan_id}/analysis/events")
    def events(scan_id: str):
        job = state.job(scan_id)
        if job is None:
            raise HTTPException(409, f"aucune analyse en cours pour le scan {scan_id}")

        def stream():
            for event in job.stream():
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        return StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-store"}
        )

    @app.get("/api/scans/{scan_id}/heat")
    def heat(scan_id: str):
        values, meta = state.view_heat(scan_id)
        return Response(
            np.ascontiguousarray(values, dtype="<f4").tobytes(),
            media_type="application/octet-stream",
            headers={
                "X-Rows": str(values.shape[0]),
                "X-Cols": str(values.shape[1]),
                "X-Cell": str(meta["cell_px"]),
                "Cache-Control": "no-store",
            },
        )

    @app.get("/api/scans/{scan_id}/annotations")
    def annotations(scan_id: str):
        return state.annotations(scan_id)

    @app.get("/api/scans/{scan_id}/zones")
    def zones(
        scan_id: str,
        share: float = Query(0.01),
        merge_distance: int = Query(MERGE_DISTANCE),
        min_cells: int = Query(MIN_CELLS),
    ):
        try:
            return state.result(scan_id, share, merge_distance, min_cells)
        except ValueError as e:
            raise HTTPException(422, str(e)) from e

    if site_dir is not None and (Path(site_dir) / "index.html").exists():
        app.mount("/", _Site(directory=str(site_dir), html=True), name="site")
    else:

        @app.get("/")
        def no_site():
            return JSONResponse(
                {
                    "detail": "site non construit : lancer « npm install && npm run build » "
                    "dans web/"
                },
                status_code=503,
            )

    return app


def load_describer(info: dict):
    try:
        from .describe import Describer
    except ImportError as e:
        raise RuntimeError(
            f"composants d'apprentissage absents ({e.name}) : relancer avec "
            "« uv run --group ml --group web defects-web »"
        ) from e
    descriptor = info["descriptor"]
    return Describer(descriptor["model"], descriptor["input_size"]).numpy


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="defects-web", description="Site local d'inspection.")
    parser.add_argument("--raw-dir", default="data/raw")
    parser.add_argument("--processed-dir", default="data/processed")
    parser.add_argument("--model-dir", default="data/processed/models/defauts")
    parser.add_argument("--site-dir", default="web/dist")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true", help="ne pas ouvrir le navigateur")
    args = parser.parse_args(argv)
    try:
        state = AppState(args.raw_dir, args.processed_dir, args.model_dir, load_describer)
    except io.UsageError as e:
        print(f"refus : {e}", file=sys.stderr)
        return 2
    import uvicorn

    url = f"http://{HOST}:{args.port}"
    print(f"Site d'inspection : {url}  (Ctrl+C pour arrêter)", flush=True)
    if not args.no_open:
        threading.Timer(1.0, webbrowser.open, args=(url,)).start()
    uvicorn.run(create_app(state, args.site_dir), host=HOST, port=args.port, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
