"""Pruebas de la grilla geoespacial y de las métricas por comuna."""

from __future__ import annotations

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import Point

from pmd import config
from pmd.geo import (
    assign_communes,
    build_transfer_edges,
    build_zones,
    compute_commune_stats,
    coverage_summary,
    summarize_communes,
    summarize_zones,
    zone_reasons,
)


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


def test_build_zones_creates_valid_grid(synthetic_geo, zones) -> None:
    assert len(zones) > 0
    assert zones["cell_id"].is_unique
    assert zones["disconnection_score"].between(0, 100).all()
    assert zones["nearest_stop_m"].ge(0).all()
    assert zones["coverage_400"].dtype == bool
    assert zones["coverage_800"].dtype == bool
    assert zones["coverage_1500"].dtype == bool
    assert zones["commune"].isin(["Comuna A", "Comuna B"]).all()
    assert {"lat", "lon", "top_stops", "access_class"}.issubset(zones.columns)

    covered = zones[zones["stop_count"] > 0]
    assert (covered["nearest_stop_m"] == 0).all()


def test_compute_commune_stats_marks_no_data(synthetic_geo, zones) -> None:
    stats = compute_commune_stats(
        synthetic_geo["communes"],
        synthetic_geo["stops"],
        zones,
        synthetic_geo["stop_routes"],
        synthetic_geo["stop_metrics"],
        synthetic_geo["centrality"],
    )
    indexed = stats.set_index("commune")
    assert bool(indexed.loc["Comuna A", "has_zones"]) is True
    assert bool(indexed.loc["Comuna B", "has_zones"]) is False
    assert np.isnan(indexed.loc["Comuna B", "disconnection"])
    assert indexed.loc["Comuna A", "stops"] == 3
    assert indexed.loc["Comuna A", "routes"] == 2
    assert indexed.loc["Comuna A", "trips"] == 45


def test_assign_communes_uses_nearest_fallback(synthetic_geo) -> None:
    stops = gpd.GeoDataFrame(
        {"stop_id": ["S1", "S2"]},
        geometry=[Point(500_000, 6_000_000), Point(599_000, 6_000_000)],
        crs=config.CRS_UTM,
    )
    result = assign_communes(stops, synthetic_geo["communes"])
    mapping = dict(zip(result["stop_id"], result["commune"]))
    assert mapping["S1"] == "Comuna A"
    assert mapping["S2"] == "Comuna B"


def test_build_transfer_edges_respects_radius() -> None:
    stops = gpd.GeoDataFrame(
        {"stop_id": ["S1", "S2"]},
        geometry=[Point(0, 0), Point(100, 0)],
        crs=config.CRS_UTM,
    )
    edges = build_transfer_edges(stops, radius_m=300)
    assert len(edges) == 1
    assert edges.iloc[0]["distance_m"] == pytest.approx(100.0, abs=0.1)

    empty = build_transfer_edges(stops, radius_m=50)
    assert empty.empty
    assert list(empty.columns) == ["from_stop", "to_stop", "distance_m"]


def test_coverage_summary(zones) -> None:
    summary = coverage_summary(zones)
    assert summary["zones_total"] == len(zones)
    assert 0 <= summary["coverage_400_pct"] <= 100
    assert 0 <= summary["coverage_800_pct"] <= 100
    assert 0 <= summary["coverage_1500_pct"] <= 100
    assert 0 <= summary["mean_score"] <= 100
    assert summary["coverage_400_pct"] <= summary["coverage_800_pct"]
    assert summary["coverage_800_pct"] <= summary["coverage_1500_pct"]


def test_zone_reasons_and_summaries(synthetic_geo, zones) -> None:
    reasons = zone_reasons(
        pd.Series(
            {
                "s_access": 1.0,
                "s_density": 0.5,
                "s_diversity": 0.2,
                "s_frequency": 0.0,
                "s_centrality": 0.0,
                "s_hospital": 0.0,
            }
        )
    )
    assert "lejanía a paraderos (100%)" in reasons

    top = summarize_zones(zones, top_n=3)
    assert len(top) == 3
    assert {"cell_id", "commune", "score", "reasons"}.issubset(top[0])

    stats = compute_commune_stats(
        synthetic_geo["communes"],
        synthetic_geo["stops"],
        zones,
        synthetic_geo["stop_routes"],
        synthetic_geo["stop_metrics"],
        synthetic_geo["centrality"],
    )
    communes = summarize_communes(stats, top_n=10)
    assert len(communes) == 2
    assert any(item["has_zones"] is False for item in communes)
