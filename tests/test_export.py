"""Pruebas de exportación a GeoJSON/JSON."""

from __future__ import annotations

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Point

from pmd import config
from pmd.export import (
    communes_geojson,
    feed_diff_payload,
    hospitals_geojson,
    zones_geojson,
)
from pmd.geo import build_zones, compute_commune_stats


@pytest.fixture
def zones(synthetic_geo):
    return build_zones(
        synthetic_geo["stops"],
        synthetic_geo["communes"],
        synthetic_geo["hospitals"],
        synthetic_geo["centrality"],
        synthetic_geo["stop_routes"],
        synthetic_geo["stop_metrics"],
        cell_size=500,
        max_distance=4_000,
    )


@pytest.fixture
def commune_stats(synthetic_geo, zones):
    return compute_commune_stats(
        synthetic_geo["communes"],
        synthetic_geo["stops"],
        zones,
        synthetic_geo["stop_routes"],
        synthetic_geo["stop_metrics"],
        synthetic_geo["centrality"],
    )


def test_zones_geojson_is_valid_feature_collection(zones) -> None:
    payload = zones_geojson(zones)
    assert payload["type"] == "FeatureCollection"
    assert len(payload["features"]) == len(zones)
    feature = payload["features"][0]
    assert feature["type"] == "Feature"
    assert feature["geometry"]["type"] in {"Polygon", "MultiPolygon"}
    props = feature["properties"]
    assert {"cell_id", "commune", "score", "reasons", "coverage_400"}.issubset(props)
    assert isinstance(props["coverage_400"], bool)
    assert 0 <= props["score"] <= 100


def test_communes_geojson_keeps_no_data_flag(commune_stats) -> None:
    payload = communes_geojson(commune_stats)
    assert payload["type"] == "FeatureCollection"
    assert len(payload["features"]) == 2
    props = {feature["properties"]["commune"]: feature["properties"] for feature in payload["features"]}
    assert props["Comuna A"]["has_zones"] is True
    assert props["Comuna B"]["has_zones"] is False
    assert props["Comuna B"]["disconnection"] is None
    assert props["Comuna A"]["analyzed_area_km2"] is not None


def test_feed_diff_payload_serializes_records() -> None:
    diff = {
        "summary": {"stops_removed": 1},
        "removed_stops": pd.DataFrame(
            [{"stop_id": "S1", "stop_name": "Uno", "trips_prev": 10}]
        ),
        "added_stops": pd.DataFrame(),
        "changed_stops": pd.DataFrame(),
        "removed_routes": pd.DataFrame(),
        "added_routes": pd.DataFrame(),
        "changed_routes": pd.DataFrame(),
    }
    payload = feed_diff_payload(diff)
    assert payload["summary"] == {"stops_removed": 1}
    assert payload["removed_stops"][0]["stop_id"] == "S1"
    assert payload["added_stops"] == []


def test_hospitals_geojson_computes_nearest_stop() -> None:
    hospitals = gpd.GeoDataFrame(
        {
            "name": ["Hospital A"],
            "commune": ["Comuna A"],
            "urgency": ["Sí"],
            "complexity": ["Alta"],
            "lat": [-33.45],
            "lon": [-70.65],
        },
        geometry=[Point(-70.65, -33.45)],
        crs=config.CRS_WGS84,
    )
    stops = gpd.GeoDataFrame(
        {"stop_id": ["S1"], "lat": [-33.45], "lon": [-70.65]},
        geometry=[Point(-70.65, -33.45)],
        crs=config.CRS_WGS84,
    )
    payload = hospitals_geojson(hospitals, stops)
    assert payload["type"] == "FeatureCollection"
    props = payload["features"][0]["properties"]
    assert props["name"] == "Hospital A"
    assert props["nearest_stop_m"] == pytest.approx(0.0, abs=1.0)
