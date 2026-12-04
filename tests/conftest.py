"""Fixtures y helpers para las pruebas de Santiago en Red."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point, box

from pmd import config
from pmd.gtfs import Feed


def make_feed(
    *,
    stops: pd.DataFrame,
    routes: pd.DataFrame,
    trips: pd.DataFrame,
    stop_times: pd.DataFrame,
) -> Feed:
    """Construye un ``Feed`` mínimo a partir de tablas ya preparadas."""
    stop_routes = (
        stop_times.groupby(["stop_id", "route_id"], as_index=False)
        .agg(stop_sequence=("stop_sequence", "min"), trips=("trip_id", "nunique"))
        .sort_values(["stop_id", "route_id"])
        .reset_index(drop=True)
    )
    stop_metrics = (
        stop_times.groupby("stop_id", as_index=False)
        .agg(
            trips=("trip_id", "nunique"),
            routes=("route_id", "nunique"),
            stop_visits=("trip_id", "size"),
        )
        .reset_index(drop=True)
    )
    route_metrics = (
        stop_times.groupby("route_id", as_index=False)
        .agg(
            trips=("trip_id", "nunique"),
            stops=("stop_id", "nunique"),
            stop_visits=("trip_id", "size"),
        )
        .reset_index(drop=True)
    )
    return Feed(
        name="test",
        path=Path("."),
        reference_date="2026-11-18",
        stops=stops,
        routes=routes,
        trips=trips,
        stop_times=stop_times,
        shapes=pd.DataFrame(),
        calendar=pd.DataFrame(),
        calendar_dates=pd.DataFrame(),
        active_services=set(trips["service_id"].astype(str)),
        stop_routes=stop_routes,
        stop_metrics=stop_metrics,
        route_metrics=route_metrics,
        route_shapes=pd.DataFrame(
            columns=["route_id", "direction_id", "shape_id", "trip_count"]
        ),
    )


@pytest.fixture
def graph_feed() -> Feed:
    """Feed pequeño con dos rutas que comparten paraderos."""
    stops = pd.DataFrame(
        {
            "stop_id": ["S1", "S2", "S3", "S4", "S5"],
            "stop_name": ["Uno", "Dos", "Tres", "Cuatro", "Cinco"],
            "lat": [-33.45, -33.46, -33.47, -33.48, -33.49],
            "lon": [-70.66, -70.65, -70.64, -70.63, -70.62],
        }
    )
    routes = pd.DataFrame(
        {
            "route_id": ["R1", "R2"],
            "route_short_name": ["R1", "R2"],
            "route_long_name": ["Ruta uno", "Ruta dos"],
            "route_color": ["1E88E5", "E53935"],
        }
    )
    trips = pd.DataFrame(
        {
            "trip_id": ["T1", "T2", "T3"],
            "route_id": ["R1", "R1", "R2"],
            "service_id": ["WEEK", "WEEK", "WEEK"],
            "direction_id": ["0", "0", "1"],
            "shape_id": ["", "", ""],
        }
    )
    stop_times = pd.DataFrame(
        {
            "trip_id": ["T1", "T1", "T1", "T2", "T2", "T3", "T3", "T3"],
            "route_id": ["R1", "R1", "R1", "R1", "R1", "R2", "R2", "R2"],
            "stop_id": ["S1", "S2", "S3", "S3", "S4", "S2", "S4", "S5"],
            "stop_sequence": [1, 2, 3, 1, 2, 1, 2, 3],
            "arrival_sec": [0, 600, 1200, 0, 500, 0, 400, 900],
            "departure_sec": [0, 600, 1200, 0, 500, 0, 400, 900],
        }
    )
    return make_feed(stops=stops, routes=routes, trips=trips, stop_times=stop_times)


@pytest.fixture
def compare_pair():
    """Dos feeds mínimos para probar la comparación y sus comunas."""
    routes = pd.DataFrame(
        {
            "route_id": ["R1"],
            "route_short_name": ["R1"],
            "route_long_name": ["Ruta uno"],
            "route_color": ["1E88E5"],
        }
    )
    previous_stops = pd.DataFrame(
        {
            "stop_id": ["S1", "S2"],
            "stop_name": ["Uno", "Dos"],
            "lat": [-33.45, -33.46],
            "lon": [-70.66, -70.65],
        }
    )
    current_stops = pd.DataFrame(
        {
            "stop_id": ["S1", "S3"],
            "stop_name": ["Uno", "Tres"],
            "lat": [-33.45, -33.47],
            "lon": [-70.66, -70.64],
        }
    )
    previous_trips = pd.DataFrame(
        {
            "trip_id": ["T1"],
            "route_id": ["R1"],
            "service_id": ["WEEK"],
            "direction_id": ["0"],
            "shape_id": [""],
        }
    )
    current_trips = previous_trips.copy()
    previous_times = pd.DataFrame(
        {
            "trip_id": ["T1", "T1"],
            "route_id": ["R1", "R1"],
            "stop_id": ["S1", "S2"],
            "stop_sequence": [1, 2],
            "arrival_sec": [0, 600],
            "departure_sec": [0, 600],
        }
    )
    current_times = pd.DataFrame(
        {
            "trip_id": ["T1", "T1"],
            "route_id": ["R1", "R1"],
            "stop_id": ["S1", "S3"],
            "stop_sequence": [1, 2],
            "arrival_sec": [0, 500],
            "departure_sec": [0, 500],
        }
    )
    previous = make_feed(
        stops=previous_stops,
        routes=routes,
        trips=previous_trips,
        stop_times=previous_times,
    )
    current = make_feed(
        stops=current_stops,
        routes=routes,
        trips=current_trips,
        stop_times=current_times,
    )
    return current, previous, {"S1": "A", "S3": "C"}, {"S1": "A", "S2": "B"}


@pytest.fixture
def synthetic_geo():
    """Capas sintéticas en UTM 19S para probar grilla y comunas."""
    crs = config.CRS_UTM
    stops = gpd.GeoDataFrame(
        {
            "stop_id": ["S1", "S2", "S3"],
            "stop_name": ["A", "B", "C"],
            "commune": ["Comuna A", "Comuna A", "Comuna A"],
        },
        geometry=[
            Point(500_000, 6_000_000),
            Point(500_200, 6_000_000),
            Point(500_400, 6_000_100),
        ],
        crs=crs,
    )
    communes = gpd.GeoDataFrame(
        {
            "name": ["Comuna A", "Comuna B"],
            "province": ["Provincia", "Provincia"],
        },
        geometry=[
            box(499_000, 5_999_000, 502_000, 6_002_000),
            box(600_000, 6_000_000, 602_000, 6_002_000),
        ],
        crs=crs,
    )
    hospitals = gpd.GeoDataFrame(
        {
            "name": ["Hospital A"],
            "commune": ["Comuna A"],
            "urgency": ["Sí"],
            "complexity": ["Alta"],
        },
        geometry=[Point(501_000, 6_001_000)],
        crs=crs,
    )
    centrality = pd.DataFrame(
        {
            "stop_id": ["S1", "S2", "S3"],
            "pagerank": [0.2, 0.3, 0.5],
            "betweenness": [0.0, 0.1, 0.0],
            "degree": [1, 2, 1],
        }
    )
    stop_routes = pd.DataFrame(
        {
            "stop_id": ["S1", "S2", "S3", "S2"],
            "route_id": ["R1", "R1", "R2", "R2"],
        }
    )
    stop_metrics = pd.DataFrame(
        {
            "stop_id": ["S1", "S2", "S3"],
            "trips": [10, 20, 15],
            "routes": [1, 2, 1],
        }
    )
    return {
        "stops": stops,
        "communes": communes,
        "hospitals": hospitals,
        "centrality": centrality,
        "stop_routes": stop_routes,
        "stop_metrics": stop_metrics,
    }
