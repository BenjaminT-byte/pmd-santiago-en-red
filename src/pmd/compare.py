"""Comparación entre dos feeds GTFS (feed vigente vs. feed histórico)."""

from __future__ import annotations

from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from . import config
from .gtfs import Feed


def _route_sets(feed: Feed) -> pd.Series:
    return (
        feed.stop_routes[["stop_id", "route_id"]]
        .drop_duplicates()
        .groupby("stop_id")["route_id"]
        .apply(lambda values: set(values))
    )


def _stops_by_route(feed: Feed) -> pd.Series:
    return (
        feed.stop_routes[["route_id", "stop_id"]]
        .drop_duplicates()
        .groupby("route_id")["stop_id"]
        .apply(lambda values: set(values))
    )


def _commune_of(stop_id: str, mapping: dict[str, str] | None) -> str:
    if not mapping:
        return "Sin comuna"
    value = mapping.get(stop_id, "Sin comuna")
    return value if isinstance(value, str) and value else "Sin comuna"


def _nearest_current_stop(
    previous_stops: pd.DataFrame, current_stops: pd.DataFrame
) -> pd.DataFrame:
    """Para cada paradero del feed anterior, distancia al paradero actual más cercano."""
    if previous_stops.empty or current_stops.empty:
        return pd.DataFrame(
            columns=[
                "stop_id",
                "nearest_current_stop_m",
                "nearest_current_stop_id",
                "nearest_current_stop_name",
            ]
        )
    prev_gdf = gpd.GeoDataFrame(
        previous_stops[["stop_id"]],
        geometry=gpd.points_from_xy(previous_stops["lon"], previous_stops["lat"]),
        crs=config.CRS_WGS84,
    ).to_crs(config.CRS_UTM)
    cur_gdf = gpd.GeoDataFrame(
        current_stops[["stop_id", "stop_name"]],
        geometry=gpd.points_from_xy(current_stops["lon"], current_stops["lat"]),
        crs=config.CRS_WGS84,
    ).to_crs(config.CRS_UTM)
    tree = cKDTree(
        np.column_stack([cur_gdf.geometry.x.to_numpy(), cur_gdf.geometry.y.to_numpy()])
    )
    distances, indices = tree.query(
        np.column_stack([prev_gdf.geometry.x.to_numpy(), prev_gdf.geometry.y.to_numpy()]),
        k=1,
    )
    result = pd.DataFrame(
        {
            "stop_id": prev_gdf["stop_id"].to_numpy(),
            "nearest_current_stop_m": np.round(distances, 1),
            "nearest_current_stop_id": cur_gdf["stop_id"].to_numpy()[indices],
            "nearest_current_stop_name": cur_gdf["stop_name"].to_numpy()[indices],
        }
    )
    return result


def compare_feeds(
    current: Feed,
    previous: Feed,
    *,
    current_communes: dict[str, str] | None = None,
    previous_communes: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Compara paraderos, rutas y frecuencias entre dos feeds.

    Parameters
    ----------
    current, previous:
        Feeds ya cargados.
    current_communes, previous_communes:
        Mapas opcionales ``stop_id -> comuna`` para enriquecer los resultados
        de la comparación (usados por el dashboard).

    Devuelve un diccionario con DataFrames listos para exportar y un resumen.
    """
    prev_stops = previous.stops.set_index("stop_id")
    cur_stops = current.stops.set_index("stop_id")
    prev_ids = set(prev_stops.index)
    cur_ids = set(cur_stops.index)

    removed_ids = sorted(prev_ids - cur_ids)
    added_ids = sorted(cur_ids - prev_ids)
    common_ids = sorted(prev_ids & cur_ids)

    prev_metrics = previous.stop_metrics.set_index("stop_id")
    cur_metrics = current.stop_metrics.set_index("stop_id")
    prev_routes_by_stop = _route_sets(previous)
    cur_routes_by_stop = _route_sets(current)

    # ------------------------------------------------------------------
    # Paraderos eliminados
    # ------------------------------------------------------------------
    removed = prev_stops.loc[removed_ids].copy() if removed_ids else pd.DataFrame()
    if not removed.empty:
        removed["trips_prev"] = prev_metrics.reindex(removed.index)["trips"].fillna(0).astype(int)
        removed["routes_prev"] = prev_routes_by_stop.reindex(removed.index).apply(
            lambda value: len(value) if isinstance(value, set) else 0
        )
        removed["lost_routes"] = prev_routes_by_stop.reindex(removed.index).apply(
            lambda value: sorted(value) if isinstance(value, set) else []
        )
        removed["lost_routes_text"] = removed["lost_routes"].apply(
            lambda values: ", ".join(values[:12])
        )
        nearest = _nearest_current_stop(
            removed.reset_index(), current.stops[["stop_id", "stop_name", "lat", "lon"]]
        )
        removed = removed.reset_index().merge(nearest, on="stop_id", how="left")
        removed["commune"] = removed["stop_id"].map(
            lambda stop_id: _commune_of(stop_id, previous_communes)
        )
        removed = removed.sort_values("trips_prev", ascending=False).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Paraderos nuevos
    # ------------------------------------------------------------------
    added = cur_stops.loc[added_ids].copy() if added_ids else pd.DataFrame()
    if not added.empty:
        added["trips_now"] = cur_metrics.reindex(added.index)["trips"].fillna(0).astype(int)
        added["routes_now"] = cur_routes_by_stop.reindex(added.index).apply(
            lambda value: len(value) if isinstance(value, set) else 0
        )
        added = added.reset_index()
        added["commune"] = added["stop_id"].map(
            lambda stop_id: _commune_of(stop_id, current_communes)
        )
        added = added.sort_values("routes_now", ascending=False).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Paraderos comunes que perdieron o ganaron rutas directas
    # ------------------------------------------------------------------
    common_rows: list[dict[str, Any]] = []
    for stop_id in common_ids:
        before = prev_routes_by_stop.get(stop_id, set())
        after = cur_routes_by_stop.get(stop_id, set())
        if not isinstance(before, set):
            before = set()
        if not isinstance(after, set):
            after = set()
        lost = before - after
        gained = after - before
        if lost or gained:
            common_rows.append(
                {
                    "stop_id": stop_id,
                    "stop_name": cur_stops.loc[stop_id, "stop_name"],
                    "commune": _commune_of(stop_id, current_communes),
                    "lat": float(cur_stops.loc[stop_id, "lat"]),
                    "lon": float(cur_stops.loc[stop_id, "lon"]),
                    "routes_before": len(before),
                    "routes_after": len(after),
                    "lost_routes": sorted(lost),
                    "gained_routes": sorted(gained),
                    "lost_routes_count": len(lost),
                    "gained_routes_count": len(gained),
                    "trips_before": int(prev_metrics["trips"].get(stop_id, 0)),
                    "trips_after": int(cur_metrics["trips"].get(stop_id, 0)),
                }
            )
    changed_stops = pd.DataFrame(common_rows)
    if not changed_stops.empty:
        changed_stops["trips_lost"] = (
            changed_stops["trips_before"] - changed_stops["trips_after"]
        ).clip(lower=0)
        changed_stops = changed_stops.sort_values(
            ["lost_routes_count", "trips_lost"], ascending=False
        ).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Rutas eliminadas / nuevas / modificadas
    # ------------------------------------------------------------------
    prev_route_ids = set(previous.routes["route_id"])
    cur_route_ids = set(current.routes["route_id"])
    removed_route_ids = sorted(prev_route_ids - cur_route_ids)
    added_route_ids = sorted(cur_route_ids - prev_route_ids)

    prev_stops_by_route = _stops_by_route(previous)
    cur_stops_by_route = _stops_by_route(current)

    removed_routes = previous.routes[previous.routes["route_id"].isin(removed_route_ids)].copy()
    if not removed_routes.empty:
        removed_routes["stops_prev"] = removed_routes["route_id"].map(
            lambda route_id: len(prev_stops_by_route.get(route_id, set()))
        )
        removed_routes["trips_prev"] = removed_routes["route_id"].map(
            previous.route_metrics.set_index("route_id")["trips"].to_dict()
        ).fillna(0).astype(int)

    added_routes = current.routes[current.routes["route_id"].isin(added_route_ids)].copy()
    if not added_routes.empty:
        added_routes["stops_now"] = added_routes["route_id"].map(
            lambda route_id: len(cur_stops_by_route.get(route_id, set()))
        )
        added_routes["trips_now"] = added_routes["route_id"].map(
            current.route_metrics.set_index("route_id")["trips"].to_dict()
        ).fillna(0).astype(int)

    route_changes: list[dict[str, Any]] = []
    for route_id in sorted(prev_route_ids & cur_route_ids):
        before = prev_stops_by_route.get(route_id, set())
        after = cur_stops_by_route.get(route_id, set())
        if not isinstance(before, set):
            before = set()
        if not isinstance(after, set):
            after = set()
        lost = before - after
        gained = after - before
        if lost or gained:
            route_changes.append(
                {
                    "route_id": route_id,
                    "stops_lost": len(lost),
                    "stops_gained": len(gained),
                    "stops_before": len(before),
                    "stops_after": len(after),
                    "lost_stop_ids": sorted(lost),
                    "gained_stop_ids": sorted(gained),
                }
            )
    changed_routes = pd.DataFrame(route_changes)
    if not changed_routes.empty:
        changed_routes = changed_routes.sort_values(
            ["stops_lost", "stops_gained"], ascending=False
        ).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Resumen
    # ------------------------------------------------------------------
    lost_route_pairs = int(
        sum(
            len(prev_routes_by_stop.get(stop_id, set()) - cur_routes_by_stop.get(stop_id, set()))
            for stop_id in common_ids
        )
    )
    stops_with_lost_routes = int(
        sum(
            1
            for stop_id in common_ids
            if prev_routes_by_stop.get(stop_id, set()) - cur_routes_by_stop.get(stop_id, set())
        )
    )
    stops_with_gained_routes = int(
        sum(
            1
            for stop_id in common_ids
            if cur_routes_by_stop.get(stop_id, set()) - prev_routes_by_stop.get(stop_id, set())
        )
    )

    summary = {
        "previous_feed": config.PREVIOUS_FEED_LABEL,
        "current_feed": config.CURRENT_FEED_LABEL,
        "previous_reference_date": previous.reference_date,
        "current_reference_date": current.reference_date,
        "stops_previous": int(len(prev_ids)),
        "stops_current": int(len(cur_ids)),
        "stops_common": int(len(common_ids)),
        "stops_removed": int(len(removed_ids)),
        "stops_added": int(len(added_ids)),
        "stops_with_lost_routes": stops_with_lost_routes,
        "stops_with_gained_routes": stops_with_gained_routes,
        "lost_route_pairs": lost_route_pairs,
        "routes_previous": int(len(prev_route_ids)),
        "routes_current": int(len(cur_route_ids)),
        "routes_removed": int(len(removed_route_ids)),
        "routes_added": int(len(added_route_ids)),
        "routes_modified": int(len(changed_routes)) if not changed_routes.empty else 0,
        "trips_previous": int(len(previous.trips)),
        "trips_current": int(len(current.trips)),
        "trips_delta": int(len(current.trips) - len(previous.trips)),
        "stop_times_previous": int(len(previous.stop_times)),
        "stop_times_current": int(len(current.stop_times)),
        "stop_times_delta": int(len(current.stop_times) - len(previous.stop_times)),
        "removed_stops_trips": int(removed["trips_prev"].sum()) if not removed.empty else 0,
        "removed_routes_stops": int(removed_routes["stops_prev"].sum()) if not removed_routes.empty else 0,
    }

    return {
        "summary": summary,
        "removed_stops": removed,
        "added_stops": added,
        "changed_stops": changed_stops,
        "removed_routes": removed_routes,
        "added_routes": added_routes,
        "changed_routes": changed_routes,
    }
