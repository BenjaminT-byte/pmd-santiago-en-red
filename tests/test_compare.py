"""Pruebas de la comparación entre feeds."""

from __future__ import annotations

from pmd.compare import compare_feeds


def test_compare_feeds_detects_removed_and_added(compare_pair) -> None:
    current, previous, current_map, previous_map = compare_pair
    result = compare_feeds(
        current,
        previous,
        current_communes=current_map,
        previous_communes=previous_map,
    )
    summary = result["summary"]
    assert summary["stops_previous"] == 2
    assert summary["stops_current"] == 2
    assert summary["stops_common"] == 1
    assert summary["stops_removed"] == 1
    assert summary["stops_added"] == 1

    removed = result["removed_stops"].iloc[0]
    assert removed["stop_id"] == "S2"
    assert removed["commune"] == "B"
    assert removed["trips_prev"] == 1

    added = result["added_stops"].iloc[0]
    assert added["stop_id"] == "S3"
    assert added["commune"] == "C"
    assert added["trips_now"] == 1


def test_compare_feeds_without_commune_map(compare_pair) -> None:
    current, previous, _, _ = compare_pair
    result = compare_feeds(current, previous)
    assert result["removed_stops"].iloc[0]["commune"] == "Sin comuna"
    assert result["added_stops"].iloc[0]["commune"] == "Sin comuna"
