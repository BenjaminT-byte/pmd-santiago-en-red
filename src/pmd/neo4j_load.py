"""Carga opcional del grafo y resultados en Neo4j."""

from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

import geopandas as gpd
import numpy as np
import pandas as pd
from neo4j import Driver, GraphDatabase

from . import config
from .geo import build_transfer_edges
from .gtfs import Feed


def get_driver() -> Driver:
    return GraphDatabase.driver(
        config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
    )


def _opt_float(value: Any) -> float | None:
    """Convierte a float, devolviendo None para NaN/Inf (Neo4j no los admite)."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _batched(rows: Sequence[Any], size: int = 5000) -> Iterable[Sequence[Any]]:
    for start in range(0, len(rows), size):
        yield rows[start : start + size]


def _run_batches(
    driver: Driver, query: str, rows: Sequence[dict[str, Any]], batch_size: int = 5000
) -> None:
    with driver.session(database=config.NEO4J_DATABASE) as session:
        for batch in _batched(rows, batch_size):
            session.run(query, rows=batch).consume()


def create_constraints(driver: Driver) -> None:
    statements = [
        "CREATE CONSTRAINT stop_id IF NOT EXISTS FOR (s:Stop) REQUIRE s.stop_id IS UNIQUE",
        "CREATE CONSTRAINT route_id IF NOT EXISTS FOR (r:Route) REQUIRE r.route_id IS UNIQUE",
        "CREATE CONSTRAINT commune_name IF NOT EXISTS FOR (c:Commune) REQUIRE c.name IS UNIQUE",
        "CREATE CONSTRAINT zone_id IF NOT EXISTS FOR (z:Zone) REQUIRE z.cell_id IS UNIQUE",
        "CREATE CONSTRAINT hospital_name IF NOT EXISTS FOR (h:Hospital) REQUIRE h.name IS UNIQUE",
        "CREATE INDEX stop_pagerank IF NOT EXISTS FOR (s:Stop) ON (s.pagerank)",
        "CREATE INDEX stop_criticality IF NOT EXISTS FOR (s:Stop) ON (s.criticality)",
        "CREATE INDEX zone_score IF NOT EXISTS FOR (z:Zone) ON (z.score)",
    ]
    with driver.session(database=config.NEO4J_DATABASE) as session:
        for statement in statements:
            session.run(statement).consume()


def clear_graph(driver: Driver) -> None:
    with driver.session(database=config.NEO4J_DATABASE) as session:
        session.run("MATCH (n) DETACH DELETE n").consume()


def load_stops(driver: Driver, feed: Feed, access: pd.DataFrame) -> int:
    stops = feed.stops.merge(access, on="stop_id", how="left")
    stops = stops.merge(
        feed.stop_metrics[["stop_id", "trips", "routes"]], on="stop_id", how="left"
    )
    stops = stops.fillna(
        {
            "trips": 0,
            "routes": 0,
            "pagerank": 0.0,
            "betweenness": 0.0,
            "degree": 0.0,
            "community": 0,
            "nearest_hospital_m": 0.0,
            "nearest_hospital_name": "",
            "criticality": 0.0,
            "commune": "Sin comuna",
        }
    )
    rows = [
        {
            "stop_id": row.stop_id,
            "name": row.stop_name,
            "code": row.stop_code,
            "commune": row.commune,
            "lat": float(row.lat),
            "lon": float(row.lon),
            "routes": int(row.routes),
            "trips": int(row.trips),
            "pagerank": float(row.pagerank),
            "betweenness": float(row.betweenness),
            "degree": int(row.degree),
            "community": int(row.community),
            "nearest_hospital_m": float(row.nearest_hospital_m),
            "nearest_hospital_name": row.nearest_hospital_name,
            "criticality": float(row.criticality),
        }
        for row in stops.itertuples()
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MERGE (s:Stop {stop_id: row.stop_id})
        SET s.name = row.name,
            s.code = row.code,
            s.commune = row.commune,
            s.lat = row.lat,
            s.lon = row.lon,
            s.routes = row.routes,
            s.trips = row.trips,
            s.pagerank = row.pagerank,
            s.betweenness = row.betweenness,
            s.degree = row.degree,
            s.community = row.community,
            s.nearest_hospital_m = row.nearest_hospital_m,
            s.nearest_hospital_name = row.nearest_hospital_name,
            s.criticality = row.criticality
        """,
        rows,
    )
    return len(rows)


def load_routes(
    driver: Driver, feed: Feed, route_communities: pd.DataFrame
) -> int:
    routes = feed.routes.set_index("route_id")
    metrics = feed.route_metrics.set_index("route_id")
    communities = (
        route_communities.set_index("route_id") if not route_communities.empty else None
    )
    rows = []
    for route_id, route in routes.iterrows():
        metric = metrics.loc[route_id] if route_id in metrics.index else None
        community = (
            int(communities.loc[route_id, "route_community"])
            if communities is not None and route_id in communities.index
            else 0
        )
        rows.append(
            {
                "route_id": route_id,
                "short_name": route["route_short_name"],
                "long_name": route["route_long_name"],
                "route_type": int(route["route_type"]),
                "color": f"#{route['route_color']}",
                "stops": int(metric["stops"]) if metric is not None else 0,
                "trips": int(metric["trips"]) if metric is not None else 0,
                "community": community,
            }
        )
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MERGE (r:Route {route_id: row.route_id})
        SET r.short_name = row.short_name,
            r.long_name = row.long_name,
            r.route_type = row.route_type,
            r.color = row.color,
            r.stops = row.stops,
            r.trips = row.trips,
            r.community = row.community
        """,
        rows,
    )
    return len(rows)


def load_communes(driver: Driver, communes_stats: gpd.GeoDataFrame) -> int:
    rows = [
        {
            "name": row.commune,
            "province": row.province,
            "area_km2": _opt_float(row.area_km2),
            "analyzed_area_km2": _opt_float(row.analyzed_area_km2),
            "stops": int(row.stops),
            "routes": int(row.routes),
            "disconnection": _opt_float(row.disconnection),
            "no_400_pct": _opt_float(row.no_400_pct),
        }
        for row in communes_stats.itertuples()
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MERGE (c:Commune {name: row.name})
        SET c.province = row.province,
            c.area_km2 = row.area_km2,
            c.analyzed_area_km2 = row.analyzed_area_km2,
            c.stops = row.stops,
            c.routes = row.routes,
            c.disconnection = row.disconnection,
            c.no_400_pct = row.no_400_pct
        """,
        rows,
    )
    return len(rows)


def load_zones(driver: Driver, zones: gpd.GeoDataFrame) -> int:
    rows = [
        {
            "cell_id": row.cell_id,
            "commune": row.commune,
            "score": float(row.score),
            "nearest_stop_m": float(row.nearest_stop_m),
            "stop_count": int(row.stop_count),
            "route_count": int(row.route_count),
            "trips": int(row.trips),
            "lat": float(row.lat),
            "lon": float(row.lon),
        }
        for row in zones.itertuples()
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MERGE (z:Zone {cell_id: row.cell_id})
        SET z.commune = row.commune,
            z.score = row.score,
            z.nearest_stop_m = row.nearest_stop_m,
            z.stop_count = row.stop_count,
            z.route_count = row.route_count,
            z.trips = row.trips,
            z.lat = row.lat,
            z.lon = row.lon
        """,
        rows,
    )
    return len(rows)


def load_hospitals(driver: Driver, hospitals: gpd.GeoDataFrame) -> int:
    rows = [
        {
            "name": row.name,
            "commune": row.commune,
            "lat": float(row.lat),
            "lon": float(row.lon),
            "urgency": row.urgency,
        }
        for row in hospitals.itertuples()
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MERGE (h:Hospital {name: row.name})
        SET h.commune = row.commune,
            h.lat = row.lat,
            h.lon = row.lon,
            h.urgency = row.urgency
        """,
        rows,
    )
    return len(rows)


def load_route_stops(driver: Driver, feed: Feed) -> int:
    rows = [
        {
            "route_id": row.route_id,
            "stop_id": row.stop_id,
            "sequence": int(row.stop_sequence),
            "trips": int(row.trips),
        }
        for row in feed.stop_routes.itertuples()
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MATCH (r:Route {route_id: row.route_id})
        MATCH (s:Stop {stop_id: row.stop_id})
        MERGE (r)-[rel:STOPS_AT]->(s)
        SET rel.sequence = row.sequence, rel.trips = row.trips
        """,
        rows,
    )
    return len(rows)


def load_next_edges(driver: Driver, edges: pd.DataFrame) -> int:
    rows = [
        {
            "from_stop": row.from_stop,
            "to_stop": row.to_stop,
            "trips": int(row.trips),
            "routes": int(row.routes),
            "travel_time": float(row.travel_time),
        }
        for row in edges.itertuples()
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MATCH (a:Stop {stop_id: row.from_stop})
        MATCH (b:Stop {stop_id: row.to_stop})
        MERGE (a)-[rel:NEXT]->(b)
        SET rel.trips = row.trips,
            rel.routes = row.routes,
            rel.travel_time = row.travel_time
        """,
        rows,
    )
    return len(rows)


def load_transfers(driver: Driver, stops_utm: gpd.GeoDataFrame) -> int:
    transfers = build_transfer_edges(stops_utm)
    rows = []
    for row in transfers.itertuples():
        rows.append(
            {
                "from_stop": row.from_stop,
                "to_stop": row.to_stop,
                "distance_m": float(row.distance_m),
            }
        )
        rows.append(
            {
                "from_stop": row.to_stop,
                "to_stop": row.from_stop,
                "distance_m": float(row.distance_m),
            }
        )
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MATCH (a:Stop {stop_id: row.from_stop})
        MATCH (b:Stop {stop_id: row.to_stop})
        MERGE (a)-[rel:TRANSFER]->(b)
        SET rel.distance_m = row.distance_m
        """,
        rows,
    )
    return len(rows)


def load_memberships(
    driver: Driver,
    feed: Feed,
    access: pd.DataFrame,
    zones: gpd.GeoDataFrame,
    stops_utm: gpd.GeoDataFrame,
) -> None:
    # Paradero → comuna
    rows = [
        {"stop_id": row.stop_id, "commune": row.commune}
        for row in access.itertuples()
        if getattr(row, "commune", None)
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MATCH (s:Stop {stop_id: row.stop_id})
        MATCH (c:Commune {name: row.commune})
        MERGE (s)-[:IN_COMMUNE]->(c)
        """,
        rows,
    )

    # Paradero → zona (mismo origen de grilla que build_zones)
    minx, miny, _, _ = stops_utm.total_bounds
    size = config.GRID_SIZE_M
    minx = np.floor(minx / size) * size
    miny = np.floor(miny / size) * size
    rows = []
    for row in stops_utm.itertuples():
        cell_x = int(np.floor((row.geometry.x - minx) / size))
        cell_y = int(np.floor((row.geometry.y - miny) / size))
        rows.append(
            {
                "stop_id": row.stop_id,
                "cell_id": f"C{cell_x}_{cell_y}",
            }
        )
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MATCH (s:Stop {stop_id: row.stop_id})
        MATCH (z:Zone {cell_id: row.cell_id})
        MERGE (s)-[:IN_ZONE]->(z)
        """,
        rows,
    )

    # Paradero → hospital más cercano
    rows = [
        {
            "stop_id": row.stop_id,
            "hospital": row.nearest_hospital_name,
            "distance_m": float(row.nearest_hospital_m),
        }
        for row in access.itertuples()
        if getattr(row, "nearest_hospital_name", None)
    ]
    _run_batches(
        driver,
        """
        UNWIND $rows AS row
        MATCH (s:Stop {stop_id: row.stop_id})
        MATCH (h:Hospital {name: row.hospital})
        MERGE (s)-[rel:NEAR_HOSPITAL]->(h)
        SET rel.distance_m = row.distance_m
        """,
        rows,
    )


def print_key_queries(driver: Driver) -> None:
    queries = {
        "Top 10 paraderos por PageRank": """
            MATCH (s:Stop)
            RETURN s.name AS paradero, s.commune AS comuna, s.routes AS rutas,
                   round(s.pagerank, 6) AS pagerank, round(s.criticality, 1) AS criticidad
            ORDER BY s.pagerank DESC LIMIT 10
        """,
        "Top 10 zonas desconectadas": """
            MATCH (z:Zone)
            RETURN z.cell_id AS zona, z.commune AS comuna, z.score AS score,
                   z.nearest_stop_m AS paradero_m, z.route_count AS rutas
            ORDER BY z.score DESC LIMIT 10
        """,
        "Comunidades de rutas": """
            MATCH (r:Route)
            RETURN r.community AS comunidad, count(*) AS rutas,
                   collect(r.short_name)[0..8] AS ejemplos
            ORDER BY rutas DESC LIMIT 10
        """,
        "Paraderos de alta centralidad lejos de hospitales": """
            MATCH (s:Stop)
            WHERE s.pagerank > 0
            RETURN s.name AS paradero, s.commune AS comuna,
                   round(s.pagerank, 6) AS pagerank,
                   round(s.nearest_hospital_m, 0) AS hospital_m,
                   round(s.criticality, 1) AS criticidad
            ORDER BY s.criticality DESC LIMIT 10
        """,
    }
    with driver.session(database=config.NEO4J_DATABASE) as session:
        for title, query in queries.items():
            print(f"\n=== {title} ===")
            result = session.run(query)
            rows = list(result)
            if not rows:
                print("(sin resultados)")
                continue
            print(" | ".join(result.keys()))
            for record in rows:
                print(" | ".join(str(record[key]) for key in result.keys()))


def run_neo4j(
    *,
    feed: Feed,
    access: pd.DataFrame,
    zones: gpd.GeoDataFrame,
    communes_stats: gpd.GeoDataFrame,
    hospitals: gpd.GeoDataFrame,
    route_communities: pd.DataFrame,
    edges: pd.DataFrame,
    stops_utm: gpd.GeoDataFrame,
    clear: bool = True,
    load_transfer: bool = True,
    show_queries: bool = True,
) -> None:
    """Carga nodos y relaciones en Neo4j."""
    print(f"[PMD] Conectando a {config.NEO4J_URI}")
    driver = get_driver()
    try:
        driver.verify_connectivity()
        print("[PMD] Creando restricciones…")
        create_constraints(driver)
        if clear:
            print("[PMD] Limpiando grafo existente…")
            clear_graph(driver)
        print("[PMD] Cargando paraderos…")
        n_stops = load_stops(driver, feed, access)
        print(f"  {n_stops} paraderos")
        print("[PMD] Cargando rutas…")
        n_routes = load_routes(driver, feed, route_communities)
        print(f"  {n_routes} rutas")
        print("[PMD] Cargando comunas, zonas y hospitales…")
        n_communes = load_communes(driver, communes_stats)
        n_zones = load_zones(driver, zones)
        n_hospitals = load_hospitals(driver, hospitals)
        print(f"  {n_communes} comunas · {n_zones} zonas · {n_hospitals} hospitales")
        print("[PMD] Cargando relación ruta-paradero…")
        n_route_stops = load_route_stops(driver, feed)
        print(f"  {n_route_stops} relaciones STOPS_AT")
        print("[PMD] Cargando aristas NEXT…")
        n_next = load_next_edges(driver, edges)
        print(f"  {n_next} relaciones NEXT")
        if load_transfer:
            print("[PMD] Cargando transbordos peatonales (300 m)…")
            n_transfer = load_transfers(driver, stops_utm)
            print(f"  {n_transfer} relaciones TRANSFER")
        print("[PMD] Cargando pertenencia a comunas, zonas y hospitales…")
        load_memberships(driver, feed, access, zones, stops_utm)
        if show_queries:
            print_key_queries(driver)
        print("[PMD] Neo4j listo.")
    finally:
        driver.close()
