"""Interfaz de línea de comandos del proyecto."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd

from . import config
from .download import download_all
from .gtfs import load_feed
from .pipeline import run_pipeline
from .utils import write_json


def cmd_download(args: argparse.Namespace) -> None:
    download_all(force=args.force)


def cmd_validate(args: argparse.Namespace) -> None:
    config.ensure_directories()
    feed = load_feed(
        config.GTFS_CURRENT_DIR,
        name="current",
        reference_date=config.CURRENT_REFERENCE_DATE,
        use_cache=args.cache,
    )
    print("=== Feed vigente ===")
    for key, value in feed.meta.items():
        if key == "active_services":
            print(f"{key:24s}: {len(value)} servicios")
        else:
            print(f"{key:24s}: {value}")
    print("\nRango de coordenadas:")
    print(f"  lat: {feed.stops['lat'].min():.5f} … {feed.stops['lat'].max():.5f}")
    print(f"  lon: {feed.stops['lon'].min():.5f} … {feed.stops['lon'].max():.5f}")
    print("\nTop 10 rutas por viajes activos:")
    top = feed.routes_with_metrics.sort_values("trips", ascending=False).head(10)
    print(top[["route_id", "route_short_name", "route_long_name", "trips", "stops"]].to_string(index=False))
    print("\nTop 10 paraderos por rutas distintas:")
    top_stops = feed.stops.merge(feed.stop_metrics, on="stop_id", how="left")
    top_stops = top_stops.sort_values(["routes", "trips"], ascending=False).head(10)
    print(top_stops[["stop_id", "stop_name", "routes", "trips"]].to_string(index=False))
    print("\nServicios activos:", ", ".join(sorted(feed.active_services)))
    print("\nArchivos de salida:")
    for path in sorted(config.WEB_DATA_DIR.glob("*")):
        print(f"  {path.name:28s} {path.stat().st_size / 1e6:8.2f} MB")


def cmd_build(args: argparse.Namespace) -> None:
    run_pipeline(
        use_cache=not args.no_cache,
        compute_betweenness=not args.no_betweenness,
        betweenness_samples=args.betweenness_samples,
        grid_size=args.grid_size,
        min_shared_routes=args.min_shared_routes,
    )


def cmd_serve(args: argparse.Namespace) -> None:
    import uvicorn

    uvicorn.run(
        "pmd.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )


def _load_artifacts() -> dict:
    """Reconstruye los artefactos necesarios para cargar PostGIS/Neo4j."""
    required = [
        config.WEB_DATA_DIR / "zones.geojson",
        config.WEB_DATA_DIR / "communes.geojson",
        config.WEB_DATA_DIR / "hospitals.geojson",
        config.PROCESSED_DIR / "stops_access.parquet",
        config.PROCESSED_DIR / "stops_centrality.parquet",
        config.PROCESSED_DIR / "stop_edges.parquet",
        config.PROCESSED_DIR / "route_communities.parquet",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit(
            "Faltan artefactos. Ejecuta `python -m pmd build` primero.\n"
            + "\n".join(f"  - {path}" for path in missing)
        )

    feed = load_feed(
        config.GTFS_CURRENT_DIR,
        name="current",
        reference_date=config.CURRENT_REFERENCE_DATE,
        use_cache=True,
    )
    access = pd.read_parquet(config.PROCESSED_DIR / "stops_access.parquet")
    centrality = pd.read_parquet(config.PROCESSED_DIR / "stops_centrality.parquet")
    zones = gpd.read_file(config.WEB_DATA_DIR / "zones.geojson")
    communes_stats = gpd.read_file(config.WEB_DATA_DIR / "communes.geojson")
    hospitals = gpd.read_file(config.WEB_DATA_DIR / "hospitals.geojson")
    route_communities = pd.read_parquet(
        config.PROCESSED_DIR / "route_communities.parquet"
    )
    edges = pd.read_parquet(config.PROCESSED_DIR / "stop_edges.parquet")

    stops_gdf = gpd.GeoDataFrame(
        feed.stops.copy(),
        geometry=gpd.points_from_xy(feed.stops["lon"], feed.stops["lat"]),
        crs=config.CRS_WGS84,
    )
    stops_gdf = stops_gdf.merge(
        access[["stop_id", "commune"]], on="stop_id", how="left"
    )
    stops_gdf["commune"] = stops_gdf["commune"].fillna("Sin comuna")
    stops_utm = stops_gdf.to_crs(config.CRS_UTM)

    return {
        "feed": feed,
        "access": access,
        "centrality": centrality,
        "zones": zones,
        "communes_stats": communes_stats,
        "hospitals": hospitals,
        "route_communities": route_communities,
        "edges": edges,
        "stops_utm": stops_utm,
    }


def cmd_postgis(args: argparse.Namespace) -> None:
    from .postgis import run_postgis

    artifacts = _load_artifacts()
    try:
        run_postgis(
            feed=artifacts["feed"],
            access=artifacts["access"],
            zones=artifacts["zones"],
            communes_stats=artifacts["communes_stats"],
            hospitals=artifacts["hospitals"],
            route_communities=artifacts["route_communities"],
            edges=artifacts["edges"],
            show_queries=not args.skip_queries,
        )
    except Exception as exc:
        print(f"[PMD] No se pudo cargar PostGIS: {exc}", file=sys.stderr)
        print(
            "  Verifica que Docker esté corriendo y ejecuta `docker compose up -d`.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc


def cmd_neo4j(args: argparse.Namespace) -> None:
    from .neo4j_load import run_neo4j

    artifacts = _load_artifacts()
    try:
        run_neo4j(
            feed=artifacts["feed"],
            access=artifacts["access"],
            zones=artifacts["zones"],
            communes_stats=artifacts["communes_stats"],
            hospitals=artifacts["hospitals"],
            route_communities=artifacts["route_communities"],
            edges=artifacts["edges"],
            stops_utm=artifacts["stops_utm"],
            clear=not args.no_clear,
            load_transfer=not args.no_transfers,
            show_queries=not args.skip_queries,
        )
    except Exception as exc:
        print(f"[PMD] No se pudo cargar Neo4j: {exc}", file=sys.stderr)
        print(
            "  Verifica que Docker esté corriendo y ejecuta `docker compose up -d`.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc


def cmd_info(args: argparse.Namespace) -> None:
    print("Santiago en Red · PMD")
    print(f"  Raíz:        {config.ROOT}")
    print(f"  Feed actual: {config.GTFS_CURRENT_DIR}")
    print(f"  Feed previo: {config.GTFS_PREVIOUS_DIR}")
    print(f"  Salidas:     {config.WEB_DATA_DIR}")
    print(f"  Dashboard:   {config.WEB_DIR / 'index.html'}")
    print("\nComandos:")
    print("  python -m pmd download   Descarga GTFS, comunas y hospitales")
    print("  python -m pmd validate   Valida el feed y muestra estadísticas")
    print("  python -m pmd build      Ejecuta el pipeline completo")
    print("  python -m pmd serve      Levanta el dashboard en http://localhost:8000")
    print("  python -m pmd postgis    Carga resultados en PostGIS (Docker)")
    print("  python -m pmd neo4j      Carga el grafo en Neo4j (Docker)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pmd",
        description="PMD · Red Metropolitana de Movilidad: GTFS + PostGIS + Neo4j + mapas.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    download = subparsers.add_parser("download", help="Descarga los datos abiertos")
    download.add_argument("--force", action="store_true", help="Sobrescribe archivos")
    download.set_defaults(func=cmd_download)

    validate = subparsers.add_parser("validate", help="Valida el feed GTFS")
    validate.add_argument("--no-cache", dest="cache", action="store_false")
    validate.set_defaults(func=cmd_validate)

    build = subparsers.add_parser("build", help="Ejecuta el pipeline completo")
    build.add_argument("--no-cache", action="store_true", help="No reutiliza caché parquet")
    build.add_argument(
        "--no-betweenness",
        action="store_true",
        help="Omite betweenness (más rápido, menos preciso)",
    )
    build.add_argument(
        "--betweenness-samples",
        type=int,
        default=config.BETWEENNESS_SAMPLES,
        help="Nodos fuente para betweenness aproximado",
    )
    build.add_argument(
        "--grid-size", type=int, default=config.GRID_SIZE_M, help="Tamaño de celda (m)"
    )
    build.add_argument(
        "--min-shared-routes",
        type=int,
        default=2,
        help="Paraderos compartidos mínimos para arista ruta-ruta",
    )
    build.set_defaults(func=cmd_build)

    serve = subparsers.add_parser("serve", help="Levanta el dashboard")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")
    serve.set_defaults(func=cmd_serve)

    postgis = subparsers.add_parser("postgis", help="Carga resultados en PostGIS")
    postgis.add_argument("--skip-queries", action="store_true")
    postgis.set_defaults(func=cmd_postgis)

    neo4j = subparsers.add_parser("neo4j", help="Carga el grafo en Neo4j")
    neo4j.add_argument("--no-clear", action="store_true", help="No borra el grafo existente")
    neo4j.add_argument("--no-transfers", action="store_true", help="Omite transbordos peatonales")
    neo4j.add_argument("--skip-queries", action="store_true")
    neo4j.set_defaults(func=cmd_neo4j)

    info = subparsers.add_parser("info", help="Muestra rutas y comandos")
    info.set_defaults(func=cmd_info)

    return parser


def _configure_console() -> None:
    """Fuerza UTF-8 en stdout/stderr para evitar UnicodeEncodeError en Windows.

    La consola de Windows usa cp1252 por defecto, que no puede representar
    caracteres como ``→``, ``≤`` o ``·``. Reconfigurar el stream permite que el
    pipeline registre mensajes en español sin abortar.
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (ValueError, OSError):
            pass


def main(argv: list[str] | None = None) -> None:
    _configure_console()
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
