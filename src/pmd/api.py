"""API FastAPI y servidor del dashboard."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config

app = FastAPI(
    title="Santiago en Red · API",
    description="Cobertura y conectividad de la Red Metropolitana de Movilidad.",
    version="1.0.0",
)


def _load_json(path: Path) -> Any:
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Falta {path.name}. Ejecuta `python -m pmd build` primero.",
        )
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@lru_cache(maxsize=1)
def _summary() -> dict[str, Any]:
    return _load_json(config.WEB_DATA_DIR / "summary.json")


@lru_cache(maxsize=1)
def _stops_index() -> dict[str, dict[str, Any]]:
    data = _load_json(config.WEB_DATA_DIR / "stops.geojson")
    return {feature["properties"]["stop_id"]: feature for feature in data["features"]}


@lru_cache(maxsize=1)
def _zones_index() -> dict[str, dict[str, Any]]:
    data = _load_json(config.WEB_DATA_DIR / "zones.geojson")
    return {feature["properties"]["cell_id"]: feature for feature in data["features"]}


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "summary_ready": (config.WEB_DATA_DIR / "summary.json").exists(),
        "stops_ready": (config.WEB_DATA_DIR / "stops.geojson").exists(),
        "zones_ready": (config.WEB_DATA_DIR / "zones.geojson").exists(),
    }


@app.get("/api/summary")
def summary() -> dict[str, Any]:
    return _summary()


@app.get("/api/stops/{stop_id}")
def stop_detail(stop_id: str) -> dict[str, Any]:
    feature = _stops_index().get(stop_id)
    if feature is None:
        raise HTTPException(status_code=404, detail="Paradero no encontrado")
    return feature


@app.get("/api/stops")
def stops_search(
    q: str = Query("", min_length=0, max_length=80),
    limit: int = Query(20, ge=1, le=200),
) -> dict[str, Any]:
    query = q.strip().lower()
    results = []
    for feature in _stops_index().values():
        props = feature["properties"]
        haystack = f"{props.get('stop_name', '')} {props.get('stop_id', '')} {props.get('commune', '')}".lower()
        if not query or query in haystack:
            results.append(props)
        if len(results) >= limit:
            break
    return {"count": len(results), "results": results}


@app.get("/api/zones/top")
def top_zones(
    limit: int = Query(50, ge=1, le=500),
    min_score: float = Query(0, ge=0, le=100),
) -> dict[str, Any]:
    data = _load_json(config.WEB_DATA_DIR / "zones.geojson")
    features = [
        feature
        for feature in data["features"]
        if feature["properties"].get("score", 0) >= min_score
    ]
    features.sort(key=lambda feature: feature["properties"].get("score", 0), reverse=True)
    return {"count": len(features[:limit]), "zones": [f["properties"] for f in features[:limit]]}


@app.get("/api/zones/{cell_id}")
def zone_detail(cell_id: str) -> dict[str, Any]:
    feature = _zones_index().get(cell_id)
    if feature is None:
        raise HTTPException(status_code=404, detail="Zona no encontrada")
    return feature


@app.get("/api/communes")
def communes() -> dict[str, Any]:
    return _load_json(config.WEB_DATA_DIR / "communes.geojson")


@app.get("/api/feed-diff")
def feed_diff() -> dict[str, Any]:
    return _load_json(config.WEB_DATA_DIR / "feed_diff.json")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(config.WEB_DIR / "index.html")


# Archivos estáticos: primero datos, luego el resto del frontend.
# Asegura que existan los directorios aunque el contenedor arranque sin volúmenes.
config.ensure_directories()
app.mount("/data", StaticFiles(directory=config.WEB_DATA_DIR), name="data")
app.mount("/", StaticFiles(directory=config.WEB_DIR, html=True), name="web")
