"""Pruebas de los cargadores PostGIS/Neo4j sin base de datos real."""

from __future__ import annotations

import math

import geopandas as gpd
import pytest
from shapely.geometry import box

from pmd import config
from pmd.postgis import _opt_text, load_zones


class _FakeCursor:
    def __init__(self) -> None:
        self.sql: str | None = None
        self.rows: list[tuple] = []

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def executemany(self, sql: str, rows) -> None:
        self.sql = sql
        self.rows = list(rows)


class _FakeConnection:
    def __init__(self) -> None:
        self.cursor_obj = _FakeCursor()
        self.committed = False

    def cursor(self) -> _FakeCursor:
        return self.cursor_obj

    def commit(self) -> None:
        self.committed = True


def _zones_frame() -> gpd.GeoDataFrame:
    return gpd.GeoDataFrame(
        {
            "cell_id": ["C1"],
            "commune": ["Paine"],
            "score": [42.5],
            "nearest_stop_m": [900.0],
            "stop_count": [0],
            "route_count": [0],
            "trips": [0],
            "avg_centrality": [0.0],
            "nearest_hospital_m": [3200.0],
            "coverage_400": [False],
            "coverage_800": [False],
            "coverage_1500": [True],
            "access_class": ["Baja cobertura (800-1500 m)"],
            "top_stops": ["Sin paraderos dentro de la celda."],
        },
        geometry=[box(-70.7, -33.5, -70.69, -33.49)],
        crs=config.CRS_WGS84,
    )


def test_load_zones_uses_exported_score_column() -> None:
    conn = _FakeConnection()
    count = load_zones(conn, _zones_frame())

    assert count == 1
    assert conn.committed is True
    row = conn.cursor_obj.rows[0]
    assert row[0] == "C1"
    assert row[2] == pytest.approx(42.5)  # columna `score` del GeoJSON
    assert row[13] == "Sin paraderos dentro de la celda."
    assert "INSERT INTO zones" in (conn.cursor_obj.sql or "")


def test_opt_text_discards_empty_and_nan() -> None:
    assert _opt_text("  Paradero  ") == "Paradero"
    assert _opt_text("") is None
    assert _opt_text(None) is None
    assert _opt_text(float("nan")) is None
    assert _opt_text(math.inf) is None
