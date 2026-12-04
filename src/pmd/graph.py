"""Construcción y análisis del grafo paradero → paradero y ruta → ruta."""

from __future__ import annotations

from collections import Counter
from itertools import combinations
from typing import Any

import networkx as nx
import numpy as np
import pandas as pd

from . import config
from .gtfs import Feed


# ---------------------------------------------------------------------------
# Aristas paradero → paradero
# ---------------------------------------------------------------------------
def build_stop_edges(feed: Feed) -> pd.DataFrame:
    """Aristas entre paraderos consecutivos de cada viaje.

    Devuelve una fila por par origen→destino con:
      - ``trips``: viajes distintos que usan el par
      - ``routes``: rutas distintas que usan el par
      - ``travel_time``: mediana de tiempo de viaje (segundos)
    """
    st = feed.stop_times.sort_values(["trip_id", "stop_sequence"]).copy()
    grouped = st.groupby("trip_id", sort=False)
    st["next_stop_id"] = grouped["stop_id"].shift(-1)
    st["next_arrival_sec"] = grouped["arrival_sec"].shift(-1)
    st["next_sequence"] = grouped["stop_sequence"].shift(-1)

    edges = st.dropna(subset=["next_stop_id", "next_sequence"]).copy()
    edges = edges[edges["next_stop_id"].astype(str) != edges["stop_id"].astype(str)]
    edges["travel_time"] = (edges["next_arrival_sec"] - edges["departure_sec"]).clip(lower=0)

    aggregated = (
        edges.groupby(["stop_id", "next_stop_id"], as_index=False)
        .agg(
            trips=("trip_id", "nunique"),
            routes=("route_id", "nunique"),
            travel_time=("travel_time", "median"),
            occurrences=("trip_id", "size"),
        )
        .rename(columns={"stop_id": "from_stop", "next_stop_id": "to_stop"})
    )
    aggregated["travel_time"] = aggregated["travel_time"].fillna(0).round(1)
    return aggregated


# ---------------------------------------------------------------------------
# Grafos NetworkX
# ---------------------------------------------------------------------------
def build_graphs(feed: Feed, edges: pd.DataFrame) -> tuple[nx.DiGraph, nx.Graph]:
    """Construye el grafo dirigido y su versión no dirigida agregada."""
    directed = nx.from_pandas_edgelist(
        edges,
        source="from_stop",
        target="to_stop",
        edge_attr=["trips", "routes", "travel_time"],
        create_using=nx.DiGraph(),
    )
    directed.add_nodes_from(feed.stops["stop_id"].astype(str))

    undirected_edges = edges.copy()
    undirected_edges["a"] = np.minimum(
        undirected_edges["from_stop"].astype(str), undirected_edges["to_stop"].astype(str)
    )
    undirected_edges["b"] = np.maximum(
        undirected_edges["from_stop"].astype(str), undirected_edges["to_stop"].astype(str)
    )
    undirected_edges = (
        undirected_edges.groupby(["a", "b"], as_index=False)
        .agg(
            trips=("trips", "sum"),
            routes=("routes", "max"),
            travel_time=("travel_time", "median"),
        )
    )
    undirected = nx.from_pandas_edgelist(
        undirected_edges,
        source="a",
        target="b",
        edge_attr=["trips", "routes", "travel_time"],
        create_using=nx.Graph(),
    )
    undirected.add_nodes_from(feed.stops["stop_id"].astype(str))
    return directed, undirected


# ---------------------------------------------------------------------------
# Centralidad y comunidades
# ---------------------------------------------------------------------------
def compute_stop_centrality(
    feed: Feed,
    directed: nx.DiGraph,
    undirected: nx.Graph,
    *,
    betweenness_samples: int = config.BETWEENNESS_SAMPLES,
    seed: int = config.LOUVAIN_SEED,
    compute_betweenness: bool = True,
) -> tuple[pd.DataFrame, list[set[str]]]:
    """Calcula centralidades y comunidades Louvain para los paraderos."""
    nodes = list(undirected.nodes())
    n_nodes = len(nodes)
    k = min(max(1, betweenness_samples), n_nodes)

    degree = dict(undirected.degree())
    weighted_degree = dict(undirected.degree(weight="trips"))
    pagerank = nx.pagerank(directed, weight="trips", alpha=0.85, tol=1e-6)
    clustering = nx.clustering(undirected)

    if compute_betweenness:
        betweenness = nx.betweenness_centrality(
            undirected,
            k=k,
            normalized=True,
            seed=seed,
            weight=None,
        )
    else:
        betweenness = {node: 0.0 for node in nodes}

    communities = nx.community.louvain_communities(
        undirected, weight="trips", seed=seed, resolution=1.0
    )
    communities = sorted(communities, key=len, reverse=True)
    community_map: dict[str, int] = {}
    for community_id, members in enumerate(communities, start=1):
        for stop_id in members:
            community_map[stop_id] = community_id

    frame = pd.DataFrame(
        {
            "stop_id": nodes,
            "degree": [degree.get(node, 0) for node in nodes],
            "weighted_degree": [weighted_degree.get(node, 0) for node in nodes],
            "pagerank": [pagerank.get(node, 0.0) for node in nodes],
            "betweenness": [betweenness.get(node, 0.0) for node in nodes],
            "clustering": [clustering.get(node, 0.0) for node in nodes],
            "community": [community_map.get(node, 0) for node in nodes],
        }
    )
    frame["community_size"] = frame["community"].map(
        frame["community"].value_counts().to_dict()
    )
    return frame, communities


# ---------------------------------------------------------------------------
# Proyección ruta → ruta
# ---------------------------------------------------------------------------
def build_route_graph(feed: Feed, min_shared: int = 2) -> tuple[nx.Graph, pd.DataFrame]:
    """Proyecta rutas que comparten paraderos.

    Cada nodo es una ruta y cada arista indica cuántos paraderos comparten.
    """
    route_stops = (
        feed.stop_routes[["route_id", "stop_id"]]
        .drop_duplicates()
        .groupby("route_id")["stop_id"]
        .apply(lambda values: set(values))
        .to_dict()
    )

    stop_to_routes: dict[str, list[str]] = {}
    for route_id, stops in route_stops.items():
        for stop_id in stops:
            stop_to_routes.setdefault(stop_id, []).append(route_id)

    pair_counts: Counter[tuple[str, str]] = Counter()
    for routes in stop_to_routes.values():
        unique_routes = sorted(set(routes))
        if len(unique_routes) < 2:
            continue
        for a, b in combinations(unique_routes, 2):
            pair_counts[(a, b)] += 1

    graph = nx.Graph()
    graph.add_nodes_from(route_stops.keys())
    rows: list[dict[str, Any]] = []
    for (a, b), shared in pair_counts.items():
        if shared < min_shared:
            continue
        union = len(route_stops[a] | route_stops[b])
        jaccard = shared / union if union else 0.0
        graph.add_edge(a, b, shared=shared, jaccard=round(jaccard, 4))
        rows.append(
            {
                "route_a": a,
                "route_b": b,
                "shared_stops": shared,
                "jaccard": round(jaccard, 4),
            }
        )

    route_edges = pd.DataFrame(rows)
    return graph, route_edges


def compute_route_communities(
    feed: Feed, route_graph: nx.Graph, seed: int = config.LOUVAIN_SEED
) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
    """Comunidades Louvain en la proyección de rutas."""
    if route_graph.number_of_edges() == 0:
        frame = pd.DataFrame(
            {"route_id": list(route_graph.nodes()), "route_community": 0}
        )
        return frame, []

    communities = nx.community.louvain_communities(
        route_graph, weight="shared", seed=seed, resolution=1.0
    )
    communities = sorted(communities, key=len, reverse=True)

    rows: list[dict[str, Any]] = []
    community_summaries: list[dict[str, Any]] = []
    routes = feed.routes.set_index("route_id")
    route_metrics = feed.route_metrics.set_index("route_id")

    for community_id, members in enumerate(communities, start=1):
        member_list = sorted(members)
        for route_id in member_list:
            rows.append({"route_id": route_id, "route_community": community_id})
        subset = routes.reindex(member_list)
        total_stops = (
            feed.stop_routes[feed.stop_routes["route_id"].isin(member_list)]["stop_id"]
            .nunique()
        )
        total_trips = int(
            route_metrics.reindex(member_list)["trips"].fillna(0).sum()
        )
        community_summaries.append(
            {
                "community_id": community_id,
                "routes": member_list,
                "route_names": subset["route_short_name"].fillna("").tolist(),
                "route_count": len(member_list),
                "unique_stops": int(total_stops),
                "trips": total_trips,
            }
        )

    frame = pd.DataFrame(rows)
    return frame, community_summaries


# ---------------------------------------------------------------------------
# Ensamblado
# ---------------------------------------------------------------------------
def analyze_graph(
    feed: Feed,
    *,
    betweenness_samples: int = config.BETWEENNESS_SAMPLES,
    compute_betweenness: bool = True,
    min_shared_routes: int = 2,
) -> dict[str, Any]:
    """Ejecuta todo el análisis de grafos y devuelve los artefactos."""
    edges = build_stop_edges(feed)
    directed, undirected = build_graphs(feed, edges)
    centrality, communities = compute_stop_centrality(
        feed,
        directed,
        undirected,
        betweenness_samples=betweenness_samples,
        compute_betweenness=compute_betweenness,
    )
    route_graph, route_edges = build_route_graph(feed, min_shared=min_shared_routes)
    route_communities, route_summaries = compute_route_communities(feed, route_graph)

    stats = {
        "nodes": int(undirected.number_of_nodes()),
        "edges": int(undirected.number_of_edges()),
        "directed_edges": int(directed.number_of_edges()),
        "density": round(nx.density(undirected), 8),
        "components": int(nx.number_connected_components(undirected)),
        "largest_component": int(
            max((len(c) for c in nx.connected_components(undirected)), default=0)
        ),
        "avg_degree": round(
            float(np.mean([d for _, d in undirected.degree()])) if len(undirected) else 0.0,
            4,
        ),
        "stop_communities": len(communities),
        "route_communities": len(route_summaries),
        "route_edges": int(route_graph.number_of_edges()),
        "betweenness_samples": int(min(betweenness_samples, len(undirected))),
        "betweenness_approximate": bool(
            compute_betweenness and betweenness_samples < len(undirected)
        ),
    }

    return {
        "edges": edges,
        "directed": directed,
        "undirected": undirected,
        "centrality": centrality,
        "stop_communities": communities,
        "route_graph": route_graph,
        "route_edges": route_edges,
        "route_communities": route_communities,
        "route_summaries": route_summaries,
        "stats": stats,
    }
