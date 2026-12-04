"""Exportación de resultados a GeoJSON/JSON para el dashboard."""

from __future__ import annotations

from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from shapely.geometry import mapping

from . import config
from .geo import (
    build_shape_geometries,
    coverage_summary,
    summarize_communes,
    summarize_zones,
    zone_reasons,
)
from .gtfs import Feed
from .utils import (
    feature_collection,
    json_default,
    point_feature,
    round_coords,
    round_float,
    round_int,
    write_json,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _geometry_feature(geometry, properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "Feature",
        "properties": properties,
        "geometry": {
            "type": geometry.geom_type,
            "coordinates": round_coords(mapping(geometry)["coordinates"], 5),
        },
    }


def _clean_properties(properties: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in properties.items():
        if isinstance(value, (np.integer,)):
            clean[key] = int(value)
        elif isinstance(value, (np.floating,)):
            clean[key] = round_float(value, 6)
        elif isinstance(value, (np.bool_,)):
            clean[key] = bool(value)
        elif isinstance(value, (list, tuple, set)):
            clean[key] = list(value)
        elif value is None:
            clean[key] = None
        elif isinstance(value, float):
            clean[key] = round_float(value, 6)
        else:
            clean[key] = value
    return clean


# ---------------------------------------------------------------------------
# Capas
# ---------------------------------------------------------------------------
def stops_geojson(
    feed: Feed,
    access: pd.DataFrame,
    centrality: pd.DataFrame,
) -> dict[str, Any]:
    stops = feed.stops.merge(access, on="stop_id", how="left")
    stops = stops.merge(
        feed.stop_metrics[["stop_id", "trips", "routes"]], on="stop_id", how="left"
    )
    # ``access`` ya incorpora las columnas de centralidad; sólo se agregan las
    # que falten para evitar sufijos ``_x``/``_y`` al hacer el merge.
    extra_centrality = [
        column
        for column in centrality.columns
        if column != "stop_id" and column not in stops.columns
    ]
    if extra_centrality:
        stops = stops.merge(
            centrality[["stop_id", *extra_centrality]], on="stop_id", how="left"
        )
    route_names = feed.routes.set_index("route_id")["route_short_name"].to_dict()
    route_lists = (
        feed.stop_routes.assign(
            short_name=feed.stop_routes["route_id"].map(route_names)
        )
        .groupby("stop_id")["short_name"]
        .apply(lambda values: sorted({str(v) for v in values if str(v)}))
        .rename("routes_list")
    )
    stops = stops.merge(route_lists.reset_index(), on="stop_id", how="left")
    stops = stops.fillna(
        {
            "trips": 0,
            "routes": 0,
            "pagerank": 0.0,
            "betweenness": 0.0,
            "degree": 0.0,
            "community": 0,
            "community_size": 0,
            "criticality": 0.0,
            "nearest_hospital_m": 0.0,
            "nearest_hospital_name": "",
            "criticality_rank": 0,
            "commune": "Sin comuna",
        }
    )
    stops["routes_list"] = stops["routes_list"].apply(
        lambda value: value if isinstance(value, list) else []
    )
    features = []
    for row in stops.itertuples():
        props = _clean_properties(
            {
                "stop_id": row.stop_id,
                "stop_name": row.stop_name,
                "stop_code": row.stop_code,
                "commune": getattr(row, "commune", "Sin comuna"),
                "routes": int(row.routes),
                "trips": int(row.trips),
                "pagerank": round(float(row.pagerank), 8),
                "betweenness": round(float(row.betweenness), 8),
                "degree": int(row.degree),
                "community": int(row.community),
                "community_size": int(row.community_size),
                "nearest_hospital_m": round_float(row.nearest_hospital_m, 0),
                "nearest_hospital_name": row.nearest_hospital_name,
                "criticality": round_float(row.criticality, 2),
                "criticality_rank": int(row.criticality_rank),
                "routes_list": list(row.routes_list) if isinstance(row.routes_list, (list, tuple)) else [],
                "lat": round(float(row.lat), 6),
                "lon": round(float(row.lon), 6),
            }
        )
        features.append(point_feature(row.lon, row.lat, props))
    return feature_collection(features)


def zones_geojson(zones: gpd.GeoDataFrame) -> dict[str, Any]:
    zones_wgs = zones.to_crs(config.CRS_WGS84)
    features = []
    for row in zones_wgs.itertuples():
        props = _clean_properties(
            {
                "cell_id": row.cell_id,
                "commune": row.commune,
                "score": round_float(row.disconnection_score, 1),
                "nearest_stop_m": round_float(row.nearest_stop_m, 0),
                "stop_count": int(row.stop_count),
                "route_count": int(row.route_count),
                "trips": int(row.trips),
                "avg_centrality": round_float(row.avg_centrality, 8),
                "max_centrality": round_float(row.max_centrality, 8),
                "nearest_hospital_m": round_float(row.nearest_hospital_m, 0),
                "nearest_hospital_name": row.nearest_hospital_name,
                "access_class": row.access_class,
                "coverage_400": bool(row.coverage_400),
                "coverage_800": bool(row.coverage_800),
                "coverage_1500": bool(row.coverage_1500),
                "s_access": round_float(row.s_access, 3),
                "s_density": round_float(row.s_density, 3),
                "s_diversity": round_float(row.s_diversity, 3),
                "s_frequency": round_float(row.s_frequency, 3),
                "s_centrality": round_float(row.s_centrality, 3),
                "s_hospital": round_float(row.s_hospital, 3),
                "top_stops": row.top_stops,
                "reasons": zone_reasons(pd.Series(row._asdict())),
                "lat": round_float(row.lat, 6),
                "lon": round_float(row.lon, 6),
            }
        )
        features.append(_geometry_feature(row.geometry, props))
    return feature_collection(features)


def routes_geojson(
    feed: Feed,
    route_communities: pd.DataFrame,
    shape_geometries: dict[str, Any],
    route_lengths: pd.DataFrame | None = None,
) -> dict[str, Any]:
    routes = feed.routes.set_index("route_id")
    route_metrics = feed.route_metrics.set_index("route_id")
    communities = route_communities.set_index("route_id") if not route_communities.empty else None
    lengths = (
        route_lengths.set_index(["route_id", "direction_id"])
        if route_lengths is not None and not route_lengths.empty
        else None
    )

    features = []
    for row in feed.route_shapes.itertuples():
        line = shape_geometries.get(str(row.shape_id))
        if line is None or line.is_empty:
            continue
        if row.route_id not in routes.index:
            continue
        route = routes.loc[row.route_id]
        metrics = route_metrics.loc[row.route_id] if row.route_id in route_metrics.index else None
        community = (
            int(communities.loc[row.route_id, "route_community"])
            if communities is not None and row.route_id in communities.index
            else 0
        )
        length_km = None
        if lengths is not None and (row.route_id, str(row.direction_id)) in lengths.index:
            length_km = float(lengths.loc[(row.route_id, str(row.direction_id)), "length_km"])
        props = _clean_properties(
            {
                "route_id": row.route_id,
                "short_name": route["route_short_name"],
                "long_name": route["route_long_name"],
                "route_type": int(route["route_type"]),
                "color": f"#{route['route_color']}",
                "direction_id": str(row.direction_id),
                "shape_id": str(row.shape_id),
                "stops": int(metrics["stops"]) if metrics is not None else 0,
                "trips": int(metrics["trips"]) if metrics is not None else 0,
                "length_km": round_float(length_km, 2),
                "community": community,
            }
        )
        features.append(_geometry_feature(line, props))
    return feature_collection(features)


def communes_geojson(communes_stats: gpd.GeoDataFrame) -> dict[str, Any]:
    data = communes_stats.to_crs(config.CRS_WGS84).copy()
    data["geometry"] = data.geometry.simplify(0.0004, preserve_topology=True)
    features = []
    for row in data.itertuples():
        props = _clean_properties(
            {
                "commune": row.commune,
                "province": row.province,
                "area_km2": round_float(row.area_km2, 2),
                "analyzed_area_km2": round_float(row.analyzed_area_km2, 2),
                "stops": int(row.stops),
                "routes": int(row.routes),
                "trips": int(row.trips),
                "zone_count": int(row.zone_count),
                "has_zones": bool(row.has_zones),
                "stop_density_km2": round_float(row.stop_density_km2, 2),
                "route_density_km2": round_float(row.route_density_km2, 2),
                "disconnection": round_float(row.disconnection, 1),
                "max_disconnection": round_float(row.max_disconnection, 1),
                "no_400_pct": round_float(row.no_400_pct, 1),
                "no_800_pct": round_float(row.no_800_pct, 1),
                "no_1500_pct": round_float(row.no_1500_pct, 1),
                "avg_centrality": round_float(row.avg_centrality, 8),
                "nearest_hospital_m": round_float(row.nearest_hospital_m, 0),
            }
        )
        features.append(_geometry_feature(row.geometry, props))
    return feature_collection(features)


def hospitals_geojson(
    hospitals: gpd.GeoDataFrame, stops: gpd.GeoDataFrame
) -> dict[str, Any]:
    if not isinstance(stops, gpd.GeoDataFrame):
        stops = gpd.GeoDataFrame(
            stops.copy(),
            geometry=gpd.points_from_xy(stops["lon"], stops["lat"]),
            crs=config.CRS_WGS84,
        )
    hospitals_utm = hospitals.to_crs(config.CRS_UTM)
    stops_utm = stops.to_crs(config.CRS_UTM)
    from scipy.spatial import cKDTree

    tree = cKDTree(
        np.column_stack([stops_utm.geometry.x.to_numpy(), stops_utm.geometry.y.to_numpy()])
    )
    distances, _ = tree.query(
        np.column_stack(
            [hospitals_utm.geometry.x.to_numpy(), hospitals_utm.geometry.y.to_numpy()]
        ),
        k=1,
    )
    features = []
    for row, distance in zip(hospitals.itertuples(), distances):
        props = _clean_properties(
            {
                "name": row.name,
                "commune": row.commune,
                "urgency": row.urgency,
                "complexity": row.complexity,
                "nearest_stop_m": round_float(distance, 0),
                "lat": round(float(row.lat), 6),
                "lon": round(float(row.lon), 6),
            }
        )
        features.append(point_feature(row.lon, row.lat, props))
    return feature_collection(features)


# ---------------------------------------------------------------------------
# Comparación de feeds
# ---------------------------------------------------------------------------
def _records(frame: pd.DataFrame, limit: int | None = None) -> list[dict[str, Any]]:
    if frame is None or frame.empty:
        return []
    data = frame.head(limit) if limit else frame
    records: list[dict[str, Any]] = []
    for record in data.to_dict(orient="records"):
        clean: dict[str, Any] = {}
        for key, value in record.items():
            if isinstance(value, (set, list, tuple)):
                clean[key] = list(value)
            elif isinstance(value, (np.integer,)):
                clean[key] = int(value)
            elif isinstance(value, (np.floating,)):
                clean[key] = round_float(value, 6)
            elif isinstance(value, (np.bool_,)):
                clean[key] = bool(value)
            elif isinstance(value, float):
                clean[key] = round_float(value, 6)
            else:
                clean[key] = value
        records.append(clean)
    return records


def lost_stops_geojson(removed: pd.DataFrame) -> dict[str, Any]:
    if removed is None or removed.empty:
        return feature_collection([])
    features = []
    for row in removed.itertuples():
        props = _clean_properties(
            {
                "stop_id": row.stop_id,
                "stop_name": row.stop_name,
                "commune": getattr(row, "commune", "Sin comuna"),
                "trips_prev": int(getattr(row, "trips_prev", 0)),
                "routes_prev": int(getattr(row, "routes_prev", 0)),
                "lost_routes_text": getattr(row, "lost_routes_text", ""),
                "nearest_current_stop_m": round_float(
                    getattr(row, "nearest_current_stop_m", None), 0
                ),
                "nearest_current_stop_name": getattr(
                    row, "nearest_current_stop_name", ""
                ),
                "lat": round(float(row.lat), 6),
                "lon": round(float(row.lon), 6),
            }
        )
        features.append(point_feature(row.lon, row.lat, props))
    return feature_collection(features)


def added_stops_geojson(added: pd.DataFrame) -> dict[str, Any]:
    if added is None or added.empty:
        return feature_collection([])
    features = []
    for row in added.itertuples():
        props = _clean_properties(
            {
                "stop_id": row.stop_id,
                "stop_name": row.stop_name,
                "commune": getattr(row, "commune", "Sin comuna"),
                "trips_now": int(getattr(row, "trips_now", 0)),
                "routes_now": int(getattr(row, "routes_now", 0)),
                "lat": round(float(row.lat), 6),
                "lon": round(float(row.lon), 6),
            }
        )
        features.append(point_feature(row.lon, row.lat, props))
    return feature_collection(features)


def feed_diff_payload(diff: dict[str, Any]) -> dict[str, Any]:
    return {
        "summary": diff["summary"],
        "removed_stops": _records(diff["removed_stops"], 80),
        "added_stops": _records(diff["added_stops"], 80),
        "changed_stops": _records(diff["changed_stops"], 120),
        "removed_routes": _records(diff["removed_routes"], 60),
        "added_routes": _records(diff["added_routes"], 60),
        "changed_routes": _records(diff["changed_routes"], 120),
    }


# ---------------------------------------------------------------------------
# Resumen y artefactos finales
# ---------------------------------------------------------------------------
def build_summary(
    feed: Feed,
    previous: Feed,
    zones: gpd.GeoDataFrame,
    communes_stats: gpd.GeoDataFrame,
    access: pd.DataFrame,
    centrality: pd.DataFrame,
    graph_stats: dict[str, Any],
    route_summaries: list[dict[str, Any]],
    diff: dict[str, Any],
    hospitals: gpd.GeoDataFrame,
) -> dict[str, Any]:
    coverage = coverage_summary(zones)
    stops = feed.stops.merge(access, on="stop_id", how="left")
    stops = stops.merge(
        feed.stop_metrics[["stop_id", "trips", "routes"]], on="stop_id", how="left"
    )
    stops = stops.fillna(
        {
            "trips": 0,
            "routes": 0,
            "pagerank": 0.0,
            "betweenness": 0.0,
            "degree": 0.0,
            "criticality": 0.0,
            "nearest_hospital_m": 0.0,
            "nearest_hospital_name": "",
            "community": 0,
            "commune": "Sin comuna",
        }
    )

    avg_routes = float(stops["routes"].mean()) if len(stops) else 0.0
    avg_trips = float(stops["trips"].mean()) if len(stops) else 0.0
    critical = stops[stops["pagerank"] > 0].sort_values(
        "criticality", ascending=False
    )
    central = stops.sort_values("pagerank", ascending=False)

    top_critical = []
    for row in critical.head(30).itertuples():
        top_critical.append(
            {
                "stop_id": row.stop_id,
                "stop_name": row.stop_name,
                "commune": getattr(row, "commune", "Sin comuna"),
                "routes": int(row.routes),
                "trips": int(row.trips),
                "pagerank": round(float(row.pagerank), 8),
                "betweenness": round(float(row.betweenness), 8),
                "nearest_hospital_m": round_float(row.nearest_hospital_m, 0),
                "nearest_hospital_name": row.nearest_hospital_name,
                "criticality": round_float(row.criticality, 2),
                "criticality_rank": int(row.criticality_rank),
                "community": int(row.community),
                "lat": round(float(row.lat), 6),
                "lon": round(float(row.lon), 6),
            }
        )

    top_central = []
    for row in central.head(30).itertuples():
        top_central.append(
            {
                "stop_id": row.stop_id,
                "stop_name": row.stop_name,
                "commune": getattr(row, "commune", "Sin comuna"),
                "routes": int(row.routes),
                "trips": int(row.trips),
                "pagerank": round(float(row.pagerank), 8),
                "betweenness": round(float(row.betweenness), 8),
                "degree": int(row.degree),
                "community": int(row.community),
                "criticality": round_float(row.criticality, 2),
                "lat": round(float(row.lat), 6),
                "lon": round(float(row.lon), 6),
            }
        )

    hist_counts, hist_edges = np.histogram(
        zones["disconnection_score"].to_numpy(), bins=np.arange(0, 101, 10)
    )
    histogram = [
        {
            "from": int(hist_edges[i]),
            "to": int(hist_edges[i + 1]),
            "count": int(hist_counts[i]),
        }
        for i in range(len(hist_counts))
    ]

    commune_list = summarize_communes(communes_stats, top_n=60)
    top_communes = sorted(
        (item for item in commune_list if item["has_zones"]),
        key=lambda item: item["disconnection"] or 0,
        reverse=True,
    )[:15]

    return {
        "meta": {
            "title": "Santiago en Red",
            "subtitle": "Cobertura y conectividad de la Red Metropolitana de Movilidad",
            "current_feed": config.CURRENT_FEED_LABEL,
            "previous_feed": config.PREVIOUS_FEED_LABEL,
            "current_reference_date": feed.reference_date,
            "previous_reference_date": previous.reference_date,
            "generated_at": pd.Timestamp.now().isoformat(timespec="seconds"),
            "grid_size_m": config.GRID_SIZE_M,
            "grid_max_distance_m": config.GRID_MAX_DISTANCE_M,
            "stops_total": int(len(feed.stops)),
            "routes_total": int(len(feed.routes)),
            "trips_total": int(len(feed.trips)),
            "stop_times_total": int(len(feed.stop_times)),
            "communes_total": int(len(communes_stats)),
            "hospitals_total": int(len(hospitals)),
            "graph_nodes": graph_stats["nodes"],
            "graph_edges": graph_stats["edges"],
            "graph_density": graph_stats["density"],
            "graph_components": graph_stats["components"],
            "graph_largest_component": graph_stats["largest_component"],
            "betweenness_samples": graph_stats["betweenness_samples"],
            "betweenness_approximate": graph_stats["betweenness_approximate"],
            "map_center": [config.SANTIAGO_CENTER[0], config.SANTIAGO_CENTER[1]],
            "map_zoom": 11,
        },
        "kpis": {
            "stops": int(len(feed.stops)),
            "routes": int(len(feed.routes)),
            "trips": int(len(feed.trips)),
            "stop_times": int(len(feed.stop_times)),
            "avg_routes_per_stop": round(avg_routes, 2),
            "avg_trips_per_stop": round(avg_trips, 1),
            "coverage_400_pct": coverage["coverage_400_pct"],
            "coverage_800_pct": coverage["coverage_800_pct"],
            "coverage_1500_pct": coverage["coverage_1500_pct"],
            "area_no_400_km2": coverage["area_no_400_km2"],
            "area_no_800_km2": coverage["area_no_800_km2"],
            "zones_total": coverage["zones_total"],
            "zones_high": coverage["zones_high"],
            "zones_very_high": coverage["zones_very_high"],
            "mean_score": coverage["mean_score"],
            "critical_stops": int((stops["criticality"] >= 80).sum()),
            "stops_with_lost_routes": diff["summary"]["stops_with_lost_routes"],
            "stops_removed": diff["summary"]["stops_removed"],
            "stops_added": diff["summary"]["stops_added"],
            "routes_removed": diff["summary"]["routes_removed"],
            "routes_added": diff["summary"]["routes_added"],
        },
        "coverage": coverage,
        "top_zones": summarize_zones(zones, top_n=40),
        "top_communes": top_communes,
        "communes": commune_list,
        "top_critical_stops": top_critical,
        "top_central_stops": top_central,
        "route_communities": sorted(
            route_summaries, key=lambda item: item["route_count"], reverse=True
        ),
        "feed_diff": diff["summary"],
        "histogram": histogram,
        "legend": {
            "score": [
                {"from": 0, "to": 20, "label": "Muy conectada", "color": "#10b981"},
                {"from": 20, "to": 40, "label": "Conectada", "color": "#84cc16"},
                {"from": 40, "to": 60, "label": "Media", "color": "#f59e0b"},
                {"from": 60, "to": 80, "label": "Desconectada", "color": "#f97316"},
                {"from": 80, "to": 100, "label": "Muy desconectada", "color": "#ef4444"},
            ]
        },
    }


def export_all(
    *,
    feed: Feed,
    previous: Feed,
    zones: gpd.GeoDataFrame,
    communes_stats: gpd.GeoDataFrame,
    access: pd.DataFrame,
    centrality: pd.DataFrame,
    graph_stats: dict[str, Any],
    route_communities: pd.DataFrame,
    route_summaries: list[dict[str, Any]],
    route_lengths: pd.DataFrame,
    hospitals: gpd.GeoDataFrame,
    diff: dict[str, Any],
) -> dict[str, Any]:
    """Escribe todas las capas y el resumen en ``web/data``."""
    config.ensure_directories()
    output = config.WEB_DATA_DIR

    shape_geometries = build_shape_geometries(feed)
    summary = build_summary(
        feed=feed,
        previous=previous,
        zones=zones,
        communes_stats=communes_stats,
        access=access,
        centrality=centrality,
        graph_stats=graph_stats,
        route_summaries=route_summaries,
        diff=diff,
        hospitals=hospitals,
    )

    write_json(output / "summary.json", summary)
    write_json(output / "stops.geojson", stops_geojson(feed, access, centrality))
    write_json(output / "zones.geojson", zones_geojson(zones))
    write_json(
        output / "routes.geojson",
        routes_geojson(feed, route_communities, shape_geometries, route_lengths),
    )
    write_json(output / "communes.geojson", communes_geojson(communes_stats))
    write_json(output / "hospitals.geojson", hospitals_geojson(hospitals, feed.stops))
    write_json(output / "lost_stops.geojson", lost_stops_geojson(diff["removed_stops"]))
    write_json(output / "added_stops.geojson", added_stops_geojson(diff["added_stops"]))
    write_json(output / "feed_diff.json", feed_diff_payload(diff))
    write_json(
        output / "route_communities.json",
        {
            "communities": sorted(
                route_summaries, key=lambda item: item["route_count"], reverse=True
            )
        },
    )

    # Artefactos de análisis reutilizables (no necesarios para el mapa).
    centrality.to_parquet(config.PROCESSED_DIR / "stops_centrality.parquet", index=False)
    access.to_parquet(config.PROCESSED_DIR / "stops_access.parquet", index=False)
    zones.drop(columns="geometry").to_parquet(
        config.PROCESSED_DIR / "zones.parquet", index=False
    )
    communes_stats.drop(columns="geometry").to_parquet(
        config.PROCESSED_DIR / "communes.parquet", index=False
    )

    return summary
