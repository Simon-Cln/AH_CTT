"""API locale d'inspection, par un client de test (aucun réseau)."""

import json

import numpy as np
import pytest

from conftest import snapshot
from defect_detection.detect import find_zones, threshold_for_share

pytest.importorskip("fastapi", reason="groupe de dépendances web absent")

from fastapi.testclient import TestClient  # noqa: E402

from defect_detection.web_server import HOST, create_app  # noqa: E402
from fakes import make_site  # noqa: E402


@pytest.fixture
def client(tmp_path):
    state, raw, processed = make_site(tmp_path)
    return TestClient(create_app(state)), raw, processed


def analyse(client, scan_id="C_9-01"):
    assert client.post(f"/api/scans/{scan_id}/analysis").json() == {"status": "en_cours"}
    events = []
    with client.stream("GET", f"/api/scans/{scan_id}/analysis/events") as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        for line in response.iter_lines():
            if line.startswith("data: "):
                events.append(json.loads(line[6:]))
    return events


def test_server_only_listens_locally():
    assert HOST == "127.0.0.1"


def test_scans_image_and_tiles(client):
    c, _, _ = client
    body = c.get("/api/scans").json()
    assert [s["id"] for s in body["scans"]] == ["C_1-01", "C_9-01"]
    assert body["model"]["name"] == "essai"
    info = c.get("/api/scans/C_9-01/image").json()
    assert (info["width"], info["height"], info["tile_size"]) == (160, 96, 512)  # pièce couchée
    assert (info["scan_width"], info["scan_height"], info["rotated"]) == (96, 160, True)
    overview = c.get("/api/scans/C_9-01/overview.jpg")
    assert overview.status_code == 200 and overview.headers["content-type"] == "image/jpeg"
    tile = c.get(f"/api/scans/C_9-01/tiles/{info['max_level']}/0_0.jpg")
    assert tile.status_code == 200 and tile.headers["content-type"] == "image/jpeg"
    assert c.get(f"/api/scans/C_9-01/tiles/{info['max_level']}/5_0.jpg").status_code == 404
    assert len(c.get("/api/scans/C_9-01/annotations").json()["shapes"]) == 1
    crop = c.get("/api/scans/C_9-01/crop.jpg?x0=10&y0=10&x1=90&y1=50&side=32")
    assert crop.status_code == 200 and crop.headers["content-type"] == "image/jpeg"
    assert c.get("/api/scans/C_9-01/crop.jpg?x0=90&y0=10&x1=20&y1=50").status_code == 422
    assert c.get("/api/scans/Z_1-01/image").status_code == 404
    assert "inconnu" in c.get("/api/scans/Z_1-01/image").json()["detail"]


def test_analysis_then_heat_and_zones_match_the_detector(client):
    c, raw, _ = client
    before = snapshot(raw)
    assert c.get("/api/scans/C_9-01/heat").status_code == 409
    assert c.get("/api/scans/C_9-01/analysis/events").status_code == 409
    events = analyse(c)
    assert [e["type"] for e in events][-1] == "done"

    response = c.get("/api/scans/C_9-01/heat")
    rows, cols = int(response.headers["x-rows"]), int(response.headers["x-cols"])
    shown = np.frombuffer(response.content, dtype="<f4").reshape(rows, cols)
    assert (rows, cols, response.headers["x-cell"]) == (12, 20, "8")
    heat = np.rot90(shown, -1)  # retour au repère du scan

    result = c.get(
        "/api/scans/C_9-01/zones", params={"share": 0.02, "merge_distance": 0, "min_cells": 1}
    ).json()
    cut, flagged = threshold_for_share(heat, 0.02)
    zones, _ = find_zones(heat, cut, 8, 96, 160)
    assert [{k: v for k, v in z.items() if k != "view"} for z in result["zones"]] == zones
    assert result["flagged_cells"] == flagged == 3
    assert [z["view"] for z in result["zones"]] == [[40, 40, 48, 48], [104, 8, 112, 24]]
    assert result["threshold"] == round(cut, 6)
    assert [(z["rank"], z["x0"], z["y0"]) for z in result["zones"]] == [(1, 48, 40), (2, 72, 104)]

    assert c.post("/api/scans/C_9-01/analysis").json() == {"status": "analyse"}  # déjà fait
    assert c.get("/api/scans").json()["scans"][1]["status"] == "analyse"
    assert snapshot(raw) == before


def test_invalid_settings_and_missing_site(client):
    c, _, _ = client
    analyse(c)
    for params in ({"share": 0}, {"share": 2}, {"merge_distance": -1}, {"min_cells": 0}):
        response = c.get("/api/scans/C_9-01/zones", params=params)
        assert response.status_code == 422 and response.json()["detail"]
    assert c.get("/").status_code == 503 and "npm run build" in c.get("/").json()["detail"]


def test_missing_model_is_explained(tmp_path):
    state, _, _ = make_site(tmp_path, with_model=False)
    c = TestClient(create_app(state))
    assert c.get("/api/scans").json()["model"] is None
    response = c.post("/api/scans/C_9-01/analysis")
    assert response.status_code == 503 and "probe_dino" in response.json()["detail"]


def test_built_site_is_served(tmp_path):
    state, _, _ = make_site(tmp_path)
    site = tmp_path / "dist"
    site.mkdir()
    (site / "index.html").write_text("<!doctype html><title>Inspection</title>", encoding="utf-8")
    c = TestClient(create_app(state, site))
    page = c.get("/")
    assert "Inspection" in page.text
    assert page.headers["cache-control"] == "no-cache"  # une reconstruction se voit au rechargement
    assert c.get("/api/scans").status_code == 200  # l'API passe avant les fichiers
