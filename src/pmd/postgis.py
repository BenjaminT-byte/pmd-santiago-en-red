"""Carga opcional de resultados en PostGIS y consultas geoespaciales."""

from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

import geopandas as gpd
import pandas as pd
import psycopg
from psycopg import Connection

from . import config
from .geo import build_shape_geometries
from .gtfs import Feed


def connect() -> Connection:
    """Abre una conexión a PostGIS usando ``DATABASE_URL``."""
    return psycopg.connect(config.DATABASE_URL, autocommit=False)


def _opt_float(value: Any) -> float | None:
    """Convierte a float, devolviendo None para NaN/Inf (comunas sin datos)."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return number


def _opt_text(value: Any) -> str | None:
    """Convierte a texto, devolviendo None para vacíos o NaN."""
    if value is None:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    text = str(value).strip()
    return text or None


def _execute_sql_file(conn: Connection, path) -> None:
    sql = path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql)
    conn.commit()


def create_schema(conn: Connection) -> None:
    _execute_sql_file(conn, config.SQL_DIR / "01_schema.sql")


def _copy_rows(
    conn: Connection, table: str, columns: Sequence[str], rows: Iterable[Sequence[Any]]
) -> None:
    with conn.cursor() as cur:
        with cur.copy(
            f"COPY {table} ({', '.join(columns)}) FROM STDIN"
        ) as copy:
            for row in rows:
                copy.write_row(row)
    conn.commit()


def load_communes(conn: Connection, communes_stats: gpd.GeoDataFrame) -> int:
    data = communes_stats.to_crs(config.CRS_WGS84)
    rows = []
    for row in data.itertuples():
        rows.append(
            (
                row.commune,
                row.province,
                float(row.area_km2),
                _opt_float(row.analyzed_area_km2),
                int(row.stops),
                int(row.routes),
                int(row.trips),
                _opt_float(row.stop_density_km2),
                _opt_float(row.route_density_km2),
                _opt_float(row.disconnection),
                _opt_float(row.max_disconnection),
                _opt_float(row.no_400_pct),
                _opt_float(row.no_800_pct),
                _opt_float(row.no_1500_pct),
                _opt_float(row.avg_centrality),
                _opt_float(row.nearest_hospital_m),
                row.geometry.wkt,
            )
        )
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO communes (
                commune, province, area_km2, analyzed_area_km2, stops, routes, trips,
                stop_density_km2, route_density_km2, disconnection,
                max_disconnection, no_400_pct, no_800_pct, no_1500_pct,
                avg_centrality, nearest_hospital_m, geom
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_Multi(ST_GeomFromText(%s, 4326))
            )
            """,
            rows,
        )
    conn.commit()
    return len(rows)


def load_hospitals(conn: Connection, hospitals: gpd.GeoDataFrame) -> int:
    data = hospitals.to_crs(config.CRS_WGS84)
    rows = [
        (
            row.name,
            row.commune,
            row.urgency,
            row.complexity,
            float(row.lat),
            float(row.lon),
            row.geometry.wkt,
        )
        for row in data.itertuples()
    ]
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO hospitals (name, commune, urgency, complexity, lat, lon, geom)
            VALUES (%s, %s, %s, %s, %s, %s, ST_SetSRID(ST_GeomFromText(%s), 4326))
            """,
            rows,
        )
    conn.commit()
    return len(rows)


def load_stops(
    conn: Connection, feed: Feed, access: pd.DataFrame
) -> int:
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
            "criticality": 0.0,
            "nearest_hospital_m": 0.0,
            "commune": "Sin comuna",
        }
    )
    rows = [
        (
            row.stop_id,
            row.stop_name,
            row.stop_code,
            row.commune,
            float(row.lat),
            float(row.lon),
            int(row.routes),
            int(row.trips),
            float(row.pagerank),
            float(row.betweenness),
            int(row.degree),
            int(row.community),
            float(row.nearest_hospital_m),
            float(row.criticality),
            float(row.lon),
            float(row.lat),
        )
        for row in stops.itertuples()
    ]
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO stops (
                stop_id, stop_name, stop_code, commune, lat, lon, routes, trips,
                pagerank, betweenness, degree, community, nearest_hospital_m,
                criticality, geom
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_SetSRID(ST_MakePoint(%s, %s), 4326)
            )
            """,
            rows,
        )
    conn.commit()
    return len(rows)


def load_routes(
    conn: Connection,
    feed: Feed,
    route_communities: pd.DataFrame,
) -> int:
    geometries = build_shape_geometries(feed)
    routes = feed.routes.set_index("route_id")
    metrics = feed.route_metrics.set_index("route_id")
    communities = (
        route_communities.set_index("route_id") if not route_communities.empty else None
    )
    rows = []
    for row in feed.route_shapes.itertuples():
        line = geometries.get(str(row.shape_id))
        if line is None or row.route_id not in routes.index:
            continue
        route = routes.loc[row.route_id]
        metric = metrics.loc[row.route_id] if row.route_id in metrics.index else None
        community = (
            int(communities.loc[row.route_id, "route_community"])
            if communities is not None and row.route_id in communities.index
            else 0
        )
        rows.append(
            (
                row.route_id,
                route["route_short_name"],
                route["route_long_name"],
                int(route["route_type"]),
                f"#{route['route_color']}",
                str(row.direction_id),
                int(metric["stops"]) if metric is not None else 0,
                int(metric["trips"]) if metric is not None else 0,
                community,
                line.wkt,
            )
        )
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO routes (
                route_id, short_name, long_name, route_type, color, direction_id,
                stops, trips, community, geom
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_Multi(ST_GeomFromText(%s, 4326))
            )
            """,
            rows,
        )
    conn.commit()
    return len(rows)


def load_route_stops(conn: Connection, feed: Feed) -> int:
    rows = [
        (row.route_id, row.stop_id, int(row.stop_sequence), int(row.trips))
        for row in feed.stop_routes.itertuples()
    ]
    _copy_rows(conn, "route_stops", ["route_id", "stop_id", "stop_sequence", "trips"], rows)
    return len(rows)


def load_edges(conn: Connection, edges: pd.DataFrame) -> int:
    rows = [
        (row.from_stop, row.to_stop, int(row.trips), int(row.routes), float(row.travel_time))
        for row in edges.itertuples()
    ]
    _copy_rows(
        conn,
        "stop_edges",
        ["from_stop", "to_stop", "trips", "routes", "travel_time"],
        rows,
    )
    return len(rows)


def load_zones(conn: Connection, zones: gpd.GeoDataFrame) -> int:
    data = zones.to_crs(config.CRS_WGS84)
    rows = []
    for row in data.itertuples():
        rows.append(
            (
                row.cell_id,
                row.commune,
                float(row.score),
                float(row.nearest_stop_m),
                int(row.stop_count),
                int(row.route_count),
                int(row.trips),
                float(row.avg_centrality),
                float(row.nearest_hospital_m),
                bool(row.coverage_400),
                bool(row.coverage_800),
                bool(row.coverage_1500),
                row.access_class,
                _opt_text(row.top_stops),
                row.geometry.wkt,
            )
        )
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO zones (
                cell_id, commune, disconnection_score, nearest_stop_m,
                stop_count, route_count, trips, avg_centrality,
                nearest_hospital_m, coverage_400, coverage_800, coverage_1500,
                access_class, top_stops, geom
            ) VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                ST_GeomFromText(%s, 4326)
            )
            """,
            rows,
        )
    conn.commit()
    return len(rows)


def create_indexes(conn: Connection) -> None:
    _execute_sql_file(conn, config.SQL_DIR / "02_indexes.sql")


def print_key_queries(conn: Connection) -> None:
    """Ejecuta y muestra las consultas principales de PostGIS."""
    queries = {
        "Top 10 zonas más desconectadas": """
            SELECT cell_id, commune, ROUND(disconnection_score::numeric, 1) AS score,
                   nearest_stop_m, route_count, stop_count
            FROM zones
            ORDER BY disconnection_score DESC
            LIMIT 10
        """,
        "Top 10 comunas por densidad de paraderos": """
            SELECT commune, stops, ROUND(area_km2::numeric, 2) AS area_km2,
                   ROUND(stop_density_km2::numeric, 2) AS paraderos_km2,
                   routes, ROUND(disconnection::numeric, 1) AS desconexion
            FROM communes
            ORDER BY stop_density_km2 DESC
            LIMIT 10
        """,
        "Paraderos de alta centralidad lejos de hospitales": """
            SELECT s.stop_name, s.commune, s.routes, s.trips,
                   ROUND(s.pagerank::numeric, 6) AS pagerank,
                   ROUND(s.nearest_hospital_m::numeric, 0) AS hospital_m
            FROM stops s
            WHERE s.pagerank > 0
            ORDER BY s.criticality DESC
            LIMIT 10
        """,
        "Cobertura por comuna (peores 10)": """
            SELECT commune, ROUND(disconnection::numeric, 1) AS desconexion,
                   no_400_pct, no_800_pct, stops
            FROM communes
            WHERE stops > 0
            ORDER BY disconnection DESC NULLS LAST
            LIMIT 10
        """,
    }
    for title, sql in queries.items():
        print(f"\n=== {title} ===")
        with conn.cursor() as cur:
            cur.execute(sql)
            columns = [desc.name for desc in cur.description]
            print(" | ".join(columns))
            for row in cur.fetchall():
                print(" | ".join(str(value) for value in row))


def run_postgis(
    *,
    feed: Feed,
    access: pd.DataFrame,
    zones: gpd.GeoDataFrame,
    communes_stats: gpd.GeoDataFrame,
    hospitals: gpd.GeoDataFrame,
    route_communities: pd.DataFrame,
    edges: pd.DataFrame,
    show_queries: bool = True,
) -> None:
    """Crea el esquema y carga todos los resultados en PostGIS."""
    print(f"[PMD] Conectando a {config.DATABASE_URL}")
    with connect() as conn:
        print("[PMD] Creando esquema…")
        create_schema(conn)
        print("[PMD] Cargando comunas…")
        n_communes = load_communes(conn, communes_stats)
        print(f"  {n_communes} comunas")
        print("[PMD] Cargando hospitales…")
        n_hospitals = load_hospitals(conn, hospitals)
        print(f"  {n_hospitals} hospitales")
        print("[PMD] Cargando paraderos…")
        n_stops = load_stops(conn, feed, access)
        print(f"  {n_stops} paraderos")
        print("[PMD] Cargando rutas…")
        n_routes = load_routes(conn, feed, route_communities)
        print(f"  {n_routes} geometrías de ruta")
        print("[PMD] Cargando relación ruta-paradero…")
        n_route_stops = load_route_stops(conn, feed)
        print(f"  {n_route_stops} pares ruta-paradero")
        print("[PMD] Cargando aristas del grafo…")
        n_edges = load_edges(conn, edges)
        print(f"  {n_edges} aristas")
        print("[PMD] Cargando zonas…")
        n_zones = load_zones(conn, zones)
        print(f"  {n_zones} celdas")
        print("[PMD] Creando índices…")
        create_indexes(conn)
        if show_queries:
            print_key_queries(conn)
        print("[PMD] PostGIS listo.")
