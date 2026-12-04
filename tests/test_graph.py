"""Pruebas del grafo de paraderos y de la proyección de rutas."""

from __future__ import annotations

from pmd.graph import (
    analyze_graph,
    build_graphs,
    build_route_graph,
    build_stop_edges,
    compute_route_communities,
    compute_stop_centrality,
)


def test_build_stop_edges(graph_feed) -> None:
    edges = build_stop_edges(graph_feed)
    pairs = set(zip(edges["from_stop"], edges["to_stop"]))
    assert pairs == {
        ("S1", "S2"),
        ("S2", "S3"),
        ("S3", "S4"),
        ("S2", "S4"),
        ("S4", "S5"),
    }
    first = edges[(edges["from_stop"] == "S1") & (edges["to_stop"] == "S2")].iloc[0]
    assert first["travel_time"] == 600
    assert first["routes"] == 1


def test_build_graphs(graph_feed) -> None:
    edges = build_stop_edges(graph_feed)
    directed, undirected = build_graphs(graph_feed, edges)
    assert directed.number_of_nodes() == 5
    assert directed.number_of_edges() == 5
    assert undirected.number_of_nodes() == 5
    assert undirected.number_of_edges() == 5


def test_compute_stop_centrality(graph_feed) -> None:
    edges = build_stop_edges(graph_feed)
    directed, undirected = build_graphs(graph_feed, edges)
    frame, communities = compute_stop_centrality(
        graph_feed,
        directed,
        undirected,
        betweenness_samples=2,
        compute_betweenness=True,
    )
    assert len(frame) == 5
    assert frame["stop_id"].is_unique
    assert abs(frame["pagerank"].sum() - 1.0) < 1e-6
    assert (frame["betweenness"] >= 0).all()
    assert len(communities) >= 1
    assert set(frame["stop_id"]) == {stop for group in communities for stop in group}


def test_build_route_graph_and_communities(graph_feed) -> None:
    route_graph, route_edges = build_route_graph(graph_feed, min_shared=2)
    assert route_graph.number_of_nodes() == 2
    assert route_graph.number_of_edges() == 1
    assert len(route_edges) == 1
    edge = route_edges.iloc[0]
    assert edge["shared_stops"] == 2
    assert edge["jaccard"] == 0.4

    frame, summaries = compute_route_communities(graph_feed, route_graph)
    assert len(frame) == 2
    assert len(summaries) == 1
    assert summaries[0]["route_count"] == 2
    assert summaries[0]["unique_stops"] == 5
    assert summaries[0]["trips"] == 3


def test_analyze_graph(graph_feed) -> None:
    result = analyze_graph(
        graph_feed,
        betweenness_samples=2,
        compute_betweenness=True,
        min_shared_routes=2,
    )
    assert result["stats"]["nodes"] == 5
    assert result["stats"]["edges"] == 5
    assert result["stats"]["route_communities"] == 1
    assert result["stats"]["route_edges"] == 1
    assert result["stats"]["betweenness_approximate"] is True
