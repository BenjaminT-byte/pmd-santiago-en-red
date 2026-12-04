"""Pruebas de lectura y filtrado de feeds GTFS."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from pmd.gtfs import active_service_ids, load_feed


def _write_csv(path: Path, rows: list[dict]) -> None:
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8")


def _write_feed(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    _write_csv(
        directory / "stops.txt",
        [
            {"stop_id": "S1", "stop_name": "  Plaza   de Armas ", "stop_code": "1", "stop_lat": "-33.4372", "stop_lon": "-70.6506", "location_type": "0"},
            {"stop_id": "S2", "stop_name": "Segundo", "stop_code": "2", "stop_lat": "-33.4400", "stop_lon": "-70.6400", "location_type": ""},
            {"stop_id": "S3", "stop_name": "Estación", "stop_code": "3", "stop_lat": "-33.4500", "stop_lon": "-70.6300", "location_type": "1"},
            {"stop_id": "S4", "stop_name": "Sin coordenada", "stop_code": "4", "stop_lat": "", "stop_lon": "-70.6200", "location_type": "0"},
            {"stop_id": "S5", "stop_name": "Quinto", "stop_code": "5", "stop_lat": "-33.4600", "stop_lon": "-70.6100", "location_type": "0"},
        ],
    )
    _write_csv(
        directory / "routes.txt",
        [
            {"route_id": "R1", "route_short_name": "R1", "route_long_name": "Ruta uno", "route_type": "3", "route_color": "1E88E5"},
            {"route_id": "R2", "route_short_name": "R2", "route_long_name": "Ruta dos", "route_type": "3", "route_color": "E53935"},
        ],
    )
    _write_csv(
        directory / "trips.txt",
        [
            {"trip_id": "T1", "route_id": "R1", "service_id": "WEEK", "direction_id": "0", "shape_id": "SH1"},
            {"trip_id": "T2", "route_id": "R2", "service_id": "SUN", "direction_id": "0", "shape_id": "SH2"},
        ],
    )
    _write_csv(
        directory / "stop_times.txt",
        [
            {"trip_id": "T1", "arrival_time": "08:00:00", "departure_time": "08:00:00", "stop_id": "S1", "stop_sequence": "1"},
            {"trip_id": "T1", "arrival_time": "08:10:00", "departure_time": "08:10:00", "stop_id": "S2", "stop_sequence": "2"},
            {"trip_id": "T2", "arrival_time": "09:00:00", "departure_time": "09:00:00", "stop_id": "S5", "stop_sequence": "1"},
            {"trip_id": "T2", "arrival_time": "09:10:00", "departure_time": "09:10:00", "stop_id": "S1", "stop_sequence": "2"},
        ],
    )
    _write_csv(
        directory / "shapes.txt",
        [
            {"shape_id": "SH1", "shape_pt_lat": "-33.4372", "shape_pt_lon": "-70.6506", "shape_pt_sequence": "1"},
            {"shape_id": "SH1", "shape_pt_lat": "-33.4400", "shape_pt_lon": "-70.6400", "shape_pt_sequence": "2"},
        ],
    )
    _write_csv(
        directory / "calendar.txt",
        [
            {
                "service_id": "WEEK",
                "monday": "1", "tuesday": "1", "wednesday": "1", "thursday": "1",
                "friday": "1", "saturday": "1", "sunday": "1",
                "start_date": "20260101", "end_date": "20261231",
            },
            {
                "service_id": "SUN",
                "monday": "0", "tuesday": "0", "wednesday": "0", "thursday": "0",
                "friday": "0", "saturday": "0", "sunday": "1",
                "start_date": "20260101", "end_date": "20261231",
            },
        ],
    )
    _write_csv(
        directory / "calendar_dates.txt",
        [{"service_id": "NONE", "date": "20260101", "exception_type": "0"}],
    )


def test_active_service_ids_applies_exceptions() -> None:
    calendar = pd.DataFrame(
        [
            {
                "service_id": "A",
                "monday": 1, "tuesday": 1, "wednesday": 1, "thursday": 1,
                "friday": 1, "saturday": 1, "sunday": 1,
                "start_date": "20260101", "end_date": "20261231",
            },
            {
                "service_id": "B",
                "monday": 0, "tuesday": 0, "wednesday": 1, "thursday": 0,
                "friday": 0, "saturday": 0, "sunday": 0,
                "start_date": "20260101", "end_date": "20261231",
            },
            {
                "service_id": "C",
                "monday": 0, "tuesday": 0, "wednesday": 0, "thursday": 0,
                "friday": 0, "saturday": 0, "sunday": 0,
                "start_date": "20260101", "end_date": "20261231",
            },
        ]
    )
    calendar_dates = pd.DataFrame(
        [
            {"service_id": "C", "date": "20261118", "exception_type": "1"},
            {"service_id": "B", "date": "20261118", "exception_type": "2"},
        ]
    )
    services = active_service_ids(calendar, calendar_dates, date(2026, 11, 18))
    assert services == {"A", "C"}


def test_active_service_ids_sunday() -> None:
    calendar = pd.DataFrame(
        [
            {
                "service_id": "WEEK",
                "monday": 1, "tuesday": 1, "wednesday": 1, "thursday": 1,
                "friday": 1, "saturday": 1, "sunday": 1,
                "start_date": "20260101", "end_date": "20261231",
            },
            {
                "service_id": "SUN",
                "monday": 0, "tuesday": 0, "wednesday": 0, "thursday": 0,
                "friday": 0, "saturday": 0, "sunday": 1,
                "start_date": "20260101", "end_date": "20261231",
            },
        ]
    )
    services = active_service_ids(calendar, pd.DataFrame(), date(2026, 11, 22))
    assert services == {"WEEK", "SUN"}


def test_load_feed_filters_and_enriches(tmp_path: Path) -> None:
    _write_feed(tmp_path / "gtfs")
    feed = load_feed(
        tmp_path / "gtfs",
        name="test",
        reference_date="2026-11-18",
        use_cache=False,
    )

    assert len(feed.stops) == 3
    assert set(feed.stops["stop_id"]) == {"S1", "S2", "S5"}
    assert feed.stops.loc[feed.stops["stop_id"] == "S1", "stop_name"].iloc[0] == "Plaza de Armas"
    assert len(feed.routes) == 2
    assert len(feed.trips) == 1
    assert len(feed.stop_times) == 2
    assert feed.active_services == {"WEEK"}
    assert feed.meta["stops_raw"] == 5
    assert feed.meta["stops"] == 3
    assert feed.meta["trips"] == 1
    assert feed.meta["stop_times"] == 2

    metrics = feed.stop_metrics.set_index("stop_id")
    assert metrics.loc["S1", "trips"] == 1
    assert metrics.loc["S1", "routes"] == 1
    assert "S5" not in metrics.index

    pairs = set(zip(feed.stop_routes["stop_id"], feed.stop_routes["route_id"]))
    assert pairs == {("S1", "R1"), ("S2", "R1")}
