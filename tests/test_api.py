"""Pruebas de los endpoints de la API FastAPI."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from pmd import api, config


def _write(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_api_endpoints(tmp_path: Path, monkeypatch) -> None:
    summary = {"meta": {"title": "Santiago en Red"}, "kpis": {"stops": 1}}
    stops = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "stop_id": "S1",
                    "stop_name": "Plaza de Armas",
                    "commune": "Santiago",
                },
                "geometry": {"type": "Point", "coordinates": [-70.65, -33.43]},
            }
        ],
    }
    zones = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"cell_id": "C1", "score": 90, "commune": "Paine"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [[-70.7, -33.5], [-70.69, -33.5], [-70.69, -33.49], [-70.7, -33.5]]
                    ],
                },
            }
        ],
    }
    communes = {"type": "FeatureCollection", "features": []}
    feed_diff = {"summary": {"stops_removed": 13}}

    _write(tmp_path / "summary.json", summary)
    _write(tmp_path / "stops.geojson", stops)
    _write(tmp_path / "zones.geojson", zones)
    _write(tmp_path / "communes.geojson", communes)
    _write(tmp_path / "feed_diff.json", feed_diff)

    monkeypatch.setattr(config, "WEB_DATA_DIR", tmp_path)
    api._summary.cache_clear()
    api._stops_index.cache_clear()
    api._zones_index.cache_clear()

    client = TestClient(api.app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["summary_ready"] is True

    assert client.get("/api/summary").json() == summary

    search = client.get("/api/stops", params={"q": "plaza", "limit": 5})
    assert search.status_code == 200
    assert search.json()["count"] == 1
    assert search.json()["results"][0]["stop_id"] == "S1"

    detail = client.get("/api/stops/S1")
    assert detail.status_code == 200
    assert detail.json()["properties"]["stop_name"] == "Plaza de Armas"

    assert client.get("/api/stops/NOEXISTE").status_code == 404

    top = client.get("/api/zones/top", params={"limit": 1, "min_score": 80})
    assert top.status_code == 200
    assert top.json()["count"] == 1
    assert top.json()["zones"][0]["cell_id"] == "C1"

    zone = client.get("/api/zones/C1")
    assert zone.status_code == 200
    assert zone.json()["properties"]["score"] == 90

    assert client.get("/api/zones/NOEXISTE").status_code == 404
    assert client.get("/api/communes").json() == communes
    assert client.get("/api/feed-diff").json() == feed_diff
