"""Pruebas de utilidades compartidas."""

from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from pmd.utils import (
    clean_text,
    feature_collection,
    parse_gtfs_time,
    percentile_rank,
    point_feature,
    round_coords,
    round_float,
    safe_div,
    write_json,
)


def test_parse_gtfs_time_handles_after_midnight() -> None:
    assert parse_gtfs_time("08:30:00") == 30_600
    assert parse_gtfs_time("25:10:30") == 90_630
    assert parse_gtfs_time("") != parse_gtfs_time("")
    assert math.isnan(parse_gtfs_time("no-es-hora"))


def test_clean_text_collapses_whitespace() -> None:
    assert clean_text("  Plaza   de   Armas \n") == "Plaza de Armas"
    assert clean_text(None) == ""
    assert clean_text(float("nan")) == ""


def test_percentile_rank_is_between_zero_and_one() -> None:
    result = percentile_rank(pd.Series([1, 2, 3, 4]))
    assert result.between(0, 1).all()
    assert result.iloc[-1] == 1.0
    assert result.iloc[0] < result.iloc[-1]


def test_round_float_discards_nan_and_infinity() -> None:
    assert round_float(1.23456, 2) == 1.23
    assert round_float(float("nan")) is None
    assert round_float(float("inf")) is None
    assert round_float(None) is None


def test_safe_div() -> None:
    assert safe_div(10, 2) == 5
    assert safe_div(10, 0) == 0
    assert safe_div(10, 0, default=-1) == -1


def test_write_json_serializes_numpy_and_sets(tmp_path) -> None:
    path = tmp_path / "payload.json"
    write_json(
        path,
        {
            "entero": np.int64(3),
            "flotante": np.float64(1.5),
            "booleano": np.bool_(True),
            "conjunto": {"b", "a"},
        },
    )
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {
        "entero": 3,
        "flotante": 1.5,
        "booleano": True,
        "conjunto": ["a", "b"],
    }


def test_geojson_helpers() -> None:
    feature = point_feature(-70.65, -33.45, {"stop_id": "S1"})
    assert feature["geometry"]["coordinates"] == [-70.65, -33.45]
    collection = feature_collection([feature])
    assert collection["type"] == "FeatureCollection"
    assert len(collection["features"]) == 1


def test_round_coords_recurses() -> None:
    coords = [[-70.123456789, -33.987654321], [-70.1, -33.2]]
    rounded = round_coords(coords, 3)
    assert rounded == [[-70.123, -33.988], [-70.1, -33.2]]
