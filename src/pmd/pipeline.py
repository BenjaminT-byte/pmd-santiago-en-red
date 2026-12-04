"""Orquestador del pipeline completo."""

from __future__ import annotations

import time
from typing import Any

import geopandas as gpd
import pandas as pd

from . import config
from .compare import compare_feeds
from .export import export_all
from .geo import (
    assign_communes,
    build_shape_geometries,
    build_zones,
    compute_commune_stats,
    compute_stop_access,
    load_communes,
    load_hospitals,
    route_shape_lengths_km,
)
from .graph import analyze_graph
from .gtfs import Feed, load_feed
from .utils import now_iso, write_json


def _log(message: str) -> None:
    print(f"[PMD] {message}", flush=True)


def _stops_geodataframe(feed: Feed) -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        feed.stops.copy(),
        geometry=gpd.points_from_xy(feed.stops["lon"], feed.stops["lat"]),
        crs=config.CRS_WGS84,
    )


def run_pipeline(
    *,
    use_cache: bool = True,
    compute_betweenness: bool = True,
    betweenness_samples: int = config.BETWEENNESS_SAMPLES,
    grid_size: int = config.GRID_SIZE_M,
    min_shared_routes: int = 2,
) -> dict[str, Any]:
    """Ejecuta ETL, análisis geoespacial, grafos, comparación y exportación."""
    config.ensure_directories()
    started = time.perf_counter()
    timings: dict[str, float] = {}

    _log("Cargando feed vigente…")
    t0 = time.perf_counter()
    current = load_feed(
        config.GTFS_CURRENT_DIR,
        name="current",
        reference_date=config.CURRENT_REFERENCE_DATE,
        use_cache=use_cache,
    )
    timings["load_current"] = round(time.perf_counter() - t0, 2)
    _log(
        f"  {len(current.stops):,} paraderos · {len(current.routes):,} rutas · "
        f"{len(current.trips):,} viajes activos · {len(current.stop_times):,} stop_times"
    )

    _log("Cargando feed histórico (29-08-2026)…")
    t0 = time.perf_counter()
    previous = load_feed(
        config.GTFS_PREVIOUS_DIR,
        name="previous",
        reference_date=config.PREVIOUS_REFERENCE_DATE,
        use_cache=use_cache,
    )
    timings["load_previous"] = round(time.perf_counter() - t0, 2)
    _log(
        f"  {len(previous.stops):,} paraderos · {len(previous.routes):,} rutas · "
        f"{len(previous.trips):,} viajes activos"
    )

    # ------------------------------------------------------------------
    # Grafos
    # ------------------------------------------------------------------
    _log("Construyendo grafo paradero → paradero y calculando centralidades…")
    t0 = time.perf_counter()
    graph = analyze_graph(
        current,
        betweenness_samples=betweenness_samples,
        compute_betweenness=compute_betweenness,
        min_shared_routes=min_shared_routes,
    )
    centrality = graph["centrality"]
    timings["graph"] = round(time.perf_counter() - t0, 2)
    _log(
        f"  {graph['stats']['nodes']:,} nodos · {graph['stats']['edges']:,} aristas · "
        f"{graph['stats']['stop_communities']} comunidades de paraderos · "
        f"{graph['stats']['route_communities']} comunidades de rutas"
    )

    # ------------------------------------------------------------------
    # Geoespacial
    # ------------------------------------------------------------------
    _log("Cargando comunas y hospitales…")
    t0 = time.perf_counter()
    communes = load_communes()
    hospitals = load_hospitals()
    timings["reference_layers"] = round(time.perf_counter() - t0, 2)
    _log(f"  {len(communes)} comunas RM · {len(hospitals)} hospitales vigentes")

    _log("Asignando comunas y calculando acceso a hospitales…")
    t0 = time.perf_counter()
    stops_gdf = _stops_geodataframe(current)
    commune_assignment = assign_communes(stops_gdf, communes)
    stops_gdf = stops_gdf.merge(commune_assignment, on="stop_id", how="left")
    stops_gdf["commune"] = stops_gdf["commune"].fillna("Sin comuna")

    stops_utm = stops_gdf.to_crs(config.CRS_UTM)
    communes_utm = communes.to_crs(config.CRS_UTM)
    hospitals_utm = hospitals.to_crs(config.CRS_UTM)
    access = compute_stop_access(stops_utm, hospitals_utm, centrality)
    timings["stop_access"] = round(time.perf_counter() - t0, 2)

    _log(f"Construyendo grilla de cobertura de {grid_size} m…")
    t0 = time.perf_counter()
    zones = build_zones(
        stops_utm,
        communes_utm,
        hospitals_utm,
        centrality,
        current.stop_routes,
        current.stop_metrics,
        cell_size=grid_size,
    )
    timings["zones"] = round(time.perf_counter() - t0, 2)
    _log(
        f"  {len(zones):,} celdas · score medio {zones['disconnection_score'].mean():.1f} · "
        f"{int((zones['disconnection_score'] >= 60).sum()):,} celdas sobre 60"
    )

    _log("Agregando métricas por comuna…")
    t0 = time.perf_counter()
    communes_stats = compute_commune_stats(
        communes,
        stops_gdf,
        zones,
        current.stop_routes,
        current.stop_metrics,
        centrality,
    )
    timings["communes"] = round(time.perf_counter() - t0, 2)

    # ------------------------------------------------------------------
    # Comparación de feeds
    # ------------------------------------------------------------------
    _log("Comparando feed vigente con feed de agosto 2026…")
    t0 = time.perf_counter()
    previous_assignment = assign_communes(_stops_geodataframe(previous), communes)
    current_commune_map = dict(
        zip(commune_assignment["stop_id"], commune_assignment["commune"])
    )
    previous_commune_map = dict(
        zip(previous_assignment["stop_id"], previous_assignment["commune"])
    )
    diff = compare_feeds(
        current,
        previous,
        current_communes=current_commune_map,
        previous_communes=previous_commune_map,
    )
    timings["compare"] = round(time.perf_counter() - t0, 2)
    _log(
        f"  {diff['summary']['stops_removed']} paraderos eliminados · "
        f"{diff['summary']['stops_added']} nuevos · "
        f"{diff['summary']['stops_with_lost_routes']} perdieron rutas directas"
    )

    # ------------------------------------------------------------------
    # Exportación
    # ------------------------------------------------------------------
    _log("Exportando capas GeoJSON y resumen del dashboard…")
    t0 = time.perf_counter()
    shape_geometries = build_shape_geometries(current)
    route_lengths = route_shape_lengths_km(shape_geometries, current.route_shapes)
    summary = export_all(
        feed=current,
        previous=previous,
        zones=zones,
        communes_stats=communes_stats,
        access=access,
        centrality=centrality,
        graph_stats=graph["stats"],
        route_communities=graph["route_communities"],
        route_summaries=graph["route_summaries"],
        route_lengths=route_lengths,
        hospitals=hospitals,
        diff=diff,
    )
    timings["export"] = round(time.perf_counter() - t0, 2)
    timings["total"] = round(time.perf_counter() - started, 2)

    # Artefactos para las cargas opcionales en PostGIS/Neo4j.
    graph["edges"].to_parquet(
        config.PROCESSED_DIR / "stop_edges.parquet", index=False
    )
    graph["route_communities"].to_parquet(
        config.PROCESSED_DIR / "route_communities.parquet", index=False
    )

    metadata = {
        "generated_at": now_iso(),
        "timings_seconds": timings,
        "current_feed": current.meta,
        "previous_feed": previous.meta,
        "graph": graph["stats"],
        "coverage": summary["coverage"],
        "kpis": summary["kpis"],
        "outputs": sorted(path.name for path in config.WEB_DATA_DIR.glob("*")),
    }
    write_json(config.PROCESSED_DIR / "run_metadata.json", metadata, compact=False)

    _log(f"Listo en {timings['total']:.1f} s. Dashboard en web/data/")
    return {
        "summary": summary,
        "feed": current,
        "previous": previous,
        "zones": zones,
        "communes": communes_stats,
        "access": access,
        "centrality": centrality,
        "graph": graph,
        "diff": diff,
        "metadata": metadata,
    }
