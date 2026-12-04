"""Lectura, limpieza y enriquecimiento de feeds GTFS estáticos."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date as Date
from pathlib import Path
from typing import Any

import pandas as pd

from . import config
from .utils import clean_text, parse_gtfs_time, write_json


# ---------------------------------------------------------------------------
# Estructura de un feed procesado
# ---------------------------------------------------------------------------
@dataclass
class Feed:
    """Feed GTFS ya filtrado y con métricas agregadas."""

    name: str
    path: Path
    reference_date: str
    stops: pd.DataFrame
    routes: pd.DataFrame
    trips: pd.DataFrame
    stop_times: pd.DataFrame
    shapes: pd.DataFrame
    calendar: pd.DataFrame
    calendar_dates: pd.DataFrame
    active_services: set[str]
    stop_routes: pd.DataFrame
    stop_metrics: pd.DataFrame
    route_metrics: pd.DataFrame
    route_shapes: pd.DataFrame
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def stops_with_routes(self) -> pd.DataFrame:
        return self.stops.merge(self.stop_metrics, on="stop_id", how="left")

    @property
    def routes_with_metrics(self) -> pd.DataFrame:
        return self.routes.merge(self.route_metrics, on="route_id", how="left")


# ---------------------------------------------------------------------------
# Helpers de lectura
# ---------------------------------------------------------------------------
def _read_csv(path: Path, **kwargs: Any) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"No se encontró {path}")
    return pd.read_csv(
        path,
        dtype=str,
        keep_default_na=False,
        na_values=[""],
        low_memory=False,
        **kwargs,
    )


def _to_int(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce").astype("Int64")


def _to_float(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series, errors="coerce")


def active_service_ids(
    calendar: pd.DataFrame,
    calendar_dates: pd.DataFrame,
    reference_date: Date | str,
) -> set[str]:
    """Servicios activos en una fecha, aplicando excepciones de ``calendar_dates``."""
    if isinstance(reference_date, str):
        reference_date = pd.to_datetime(reference_date).date()
    day_column = reference_date.strftime("%A").lower()

    active: set[str] = set()
    if not calendar.empty and day_column in calendar.columns:
        cal = calendar.copy()
        for column in (
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        ):
            if column in cal.columns:
                cal[column] = pd.to_numeric(cal[column], errors="coerce").fillna(0).astype(int)
        start = pd.to_datetime(cal["start_date"], format="%Y%m%d", errors="coerce").dt.date
        end = pd.to_datetime(cal["end_date"], format="%Y%m%d", errors="coerce").dt.date
        mask = (
            (start <= reference_date)
            & (end >= reference_date)
            & (cal[day_column] == 1)
        )
        active = set(cal.loc[mask, "service_id"].dropna().astype(str))

    if not calendar_dates.empty:
        date_text = reference_date.strftime("%Y%m%d")
        exceptions = calendar_dates[
            calendar_dates["date"].astype(str).str.strip() == date_text
        ]
        for _, row in exceptions.iterrows():
            service_id = str(row["service_id"])
            if str(row.get("exception_type", "")).strip() == "1":
                active.add(service_id)
            elif str(row.get("exception_type", "")).strip() == "2":
                active.discard(service_id)

    return active


# ---------------------------------------------------------------------------
# Carga principal
# ---------------------------------------------------------------------------
def load_feed(
    path: Path,
    *,
    name: str,
    reference_date: Date | str,
    use_cache: bool = True,
) -> Feed:
    """Lee un feed GTFS y devuelve un :class:`Feed` enriquecido.

    Parameters
    ----------
    path:
        Carpeta que contiene los ``.txt`` del feed.
    name:
        Etiqueta usada para el caché (``current`` / ``previous``).
    reference_date:
        Fecha representativa para calcular servicios y frecuencias.
    use_cache:
        Si existe un caché válido, se reutiliza.
    """
    reference_text = (
        reference_date.isoformat()
        if isinstance(reference_date, Date)
        else str(reference_date)
    )
    cache_dir = config.PROCESSED_DIR / "cache" / f"feed_{name}"
    cache_meta_path = cache_dir / "meta.json"

    if use_cache and cache_meta_path.exists():
        try:
            cached = _load_cache(cache_dir, name, path, reference_text)
            if cached is not None:
                return cached
        except Exception:
            # Un caché corrupto no debe romper el pipeline.
            pass

    stops_raw = _read_csv(path / "stops.txt")
    routes_raw = _read_csv(path / "routes.txt")
    trips_raw = _read_csv(path / "trips.txt")
    stop_times_raw = _read_csv(path / "stop_times.txt")
    shapes_raw = _read_csv(path / "shapes.txt")
    calendar = _read_csv(path / "calendar.txt") if (path / "calendar.txt").exists() else pd.DataFrame()
    calendar_dates = (
        _read_csv(path / "calendar_dates.txt")
        if (path / "calendar_dates.txt").exists()
        else pd.DataFrame()
    )

    # ------------------------------------------------------------------
    # Paraderos: sólo puntos de parada (location_type = 0) con coordenadas
    # ------------------------------------------------------------------
    stops = stops_raw.copy()
    stops["location_type"] = stops.get("location_type", "0").fillna("0").astype(str).str.strip()
    stops = stops[stops["location_type"].isin(["", "0"])].copy()
    stops["stop_lat"] = _to_float(stops["stop_lat"])
    stops["stop_lon"] = _to_float(stops["stop_lon"])
    stops = stops.dropna(subset=["stop_lat", "stop_lon"])
    stops = stops[
        stops["stop_lat"].between(-90, 90) & stops["stop_lon"].between(-180, 180)
    ]
    stops["stop_id"] = stops["stop_id"].astype(str).str.strip()
    stops["stop_name"] = stops["stop_name"].map(clean_text)
    stops["stop_code"] = stops.get("stop_code", "").map(clean_text)
    stops = stops.drop_duplicates(subset=["stop_id"]).reset_index(drop=True)
    stops["lat"] = stops["stop_lat"].astype(float)
    stops["lon"] = stops["stop_lon"].astype(float)

    # ------------------------------------------------------------------
    # Rutas
    # ------------------------------------------------------------------
    routes = routes_raw.copy()
    routes["route_id"] = routes["route_id"].astype(str).str.strip()
    routes["route_short_name"] = routes.get("route_short_name", "").map(clean_text)
    routes["route_long_name"] = routes.get("route_long_name", "").map(clean_text)
    routes["route_type"] = _to_int(routes.get("route_type", 3)).fillna(3).astype(int)
    routes["route_color"] = (
        routes.get("route_color", "").map(clean_text).str.replace("#", "", regex=False)
    )
    routes.loc[routes["route_color"].str.len() != 6, "route_color"] = "1E88E5"
    routes = routes.drop_duplicates(subset=["route_id"]).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Viajes y servicios activos
    # ------------------------------------------------------------------
    trips = trips_raw.copy()
    trips["trip_id"] = trips["trip_id"].astype(str).str.strip()
    trips["route_id"] = trips["route_id"].astype(str).str.strip()
    trips["service_id"] = trips["service_id"].astype(str).str.strip()
    trips["direction_id"] = trips.get("direction_id", "0").fillna("0").astype(str)
    trips["shape_id"] = trips.get("shape_id", "").map(clean_text)
    trips = trips.drop_duplicates(subset=["trip_id"])

    services = active_service_ids(calendar, calendar_dates, reference_text)
    if services:
        active_trips = trips[trips["service_id"].isin(services)].copy()
    else:
        # Si el feed no trae calendario utilizable, se usan todos los viajes.
        active_trips = trips.copy()
        services = set(trips["service_id"].unique())

    # ------------------------------------------------------------------
    # stop_times enriquecido
    # ------------------------------------------------------------------
    stop_times = stop_times_raw.copy()
    stop_times["trip_id"] = stop_times["trip_id"].astype(str).str.strip()
    stop_times["stop_id"] = stop_times["stop_id"].astype(str).str.strip()
    stop_times["stop_sequence"] = _to_int(stop_times["stop_sequence"])
    stop_times["arrival_sec"] = stop_times["arrival_time"].map(parse_gtfs_time)
    stop_times["departure_sec"] = stop_times["departure_time"].map(parse_gtfs_time)
    stop_times = stop_times.dropna(subset=["stop_sequence"])
    stop_times["stop_sequence"] = stop_times["stop_sequence"].astype(int)
    stop_times = stop_times.merge(
        active_trips[["trip_id", "route_id", "direction_id", "service_id"]],
        on="trip_id",
        how="inner",
    )
    stop_times = stop_times.sort_values(["trip_id", "stop_sequence"]).reset_index(drop=True)
    stop_times = stop_times[
        [
            "trip_id",
            "route_id",
            "direction_id",
            "service_id",
            "stop_id",
            "stop_sequence",
            "arrival_time",
            "departure_time",
            "arrival_sec",
            "departure_sec",
        ]
    ]

    # ------------------------------------------------------------------
    # Shapes
    # ------------------------------------------------------------------
    shapes = shapes_raw.copy()
    shapes["shape_id"] = shapes["shape_id"].astype(str).str.strip()
    shapes["shape_pt_lat"] = _to_float(shapes["shape_pt_lat"])
    shapes["shape_pt_lon"] = _to_float(shapes["shape_pt_lon"])
    shapes["shape_pt_sequence"] = _to_int(shapes["shape_pt_sequence"])
    shapes = shapes.dropna(subset=["shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"])
    shapes["shape_pt_sequence"] = shapes["shape_pt_sequence"].astype(int)
    shapes = shapes.sort_values(["shape_id", "shape_pt_sequence"]).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Métricas por paradero y por ruta
    # ------------------------------------------------------------------
    stop_routes = (
        stop_times.groupby(["stop_id", "route_id"], as_index=False)
        .agg(
            stop_sequence=("stop_sequence", "min"),
            trips=("trip_id", "nunique"),
        )
        .sort_values(["stop_id", "route_id"])
        .reset_index(drop=True)
    )

    stop_metrics = (
        stop_times.groupby("stop_id", as_index=False)
        .agg(
            trips=("trip_id", "nunique"),
            routes=("route_id", "nunique"),
            stop_visits=("trip_id", "size"),
            first_departure=("departure_sec", "min"),
            last_arrival=("arrival_sec", "max"),
        )
        .reset_index(drop=True)
    )

    route_metrics = (
        stop_times.groupby("route_id", as_index=False)
        .agg(
            trips=("trip_id", "nunique"),
            stops=("stop_id", "nunique"),
            stop_visits=("trip_id", "size"),
            first_departure=("departure_sec", "min"),
            last_arrival=("arrival_sec", "max"),
        )
        .reset_index(drop=True)
    )

    # Forma representativa por ruta y sentido (la usada por más viajes).
    shape_counts = (
        active_trips.dropna(subset=["shape_id"])
        .loc[lambda df: df["shape_id"].astype(str).str.len() > 0]
        .groupby(["route_id", "direction_id", "shape_id"], as_index=False)
        .size()
        .rename(columns={"size": "trip_count"})
    )
    if not shape_counts.empty:
        best = shape_counts.loc[
            shape_counts.groupby(["route_id", "direction_id"])["trip_count"].idxmax()
        ]
        route_shapes = best.reset_index(drop=True)
    else:
        route_shapes = pd.DataFrame(
            columns=["route_id", "direction_id", "shape_id", "trip_count"]
        )

    meta = {
        "name": name,
        "path": str(path),
        "reference_date": reference_text,
        "stops_raw": int(len(stops_raw)),
        "stops": int(len(stops)),
        "routes": int(len(routes)),
        "trips": int(len(active_trips)),
        "trips_total": int(len(trips)),
        "stop_times": int(len(stop_times)),
        "stop_times_raw": int(len(stop_times_raw)),
        "shapes": int(len(shapes)),
        "active_services": sorted(services),
        "calendar_services": int(len(calendar)) if not calendar.empty else 0,
    }

    feed = Feed(
        name=name,
        path=path,
        reference_date=reference_text,
        stops=stops,
        routes=routes,
        trips=active_trips,
        stop_times=stop_times,
        shapes=shapes,
        calendar=calendar,
        calendar_dates=calendar_dates,
        active_services=services,
        stop_routes=stop_routes,
        stop_metrics=stop_metrics,
        route_metrics=route_metrics,
        route_shapes=route_shapes,
        meta=meta,
    )

    if use_cache:
        _save_cache(feed, cache_dir)

    return feed


# ---------------------------------------------------------------------------
# Caché
# ---------------------------------------------------------------------------
_CACHE_FRAMES = {
    "stops": "stops.parquet",
    "routes": "routes.parquet",
    "trips": "trips.parquet",
    "stop_times": "stop_times.parquet",
    "shapes": "shapes.parquet",
    "calendar": "calendar.parquet",
    "calendar_dates": "calendar_dates.parquet",
    "stop_routes": "stop_routes.parquet",
    "stop_metrics": "stop_metrics.parquet",
    "route_metrics": "route_metrics.parquet",
    "route_shapes": "route_shapes.parquet",
}


def _save_cache(feed: Feed, cache_dir: Path) -> None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    for attribute, filename in _CACHE_FRAMES.items():
        frame: pd.DataFrame = getattr(feed, attribute)
        frame.to_parquet(cache_dir / filename, index=False)
    meta = dict(feed.meta)
    meta["active_services"] = sorted(feed.active_services)
    write_json(cache_dir / "meta.json", meta, compact=False)


def _load_cache(
    cache_dir: Path, name: str, path: Path, reference_text: str
) -> Feed | None:
    meta_path = cache_dir / "meta.json"
    if not meta_path.exists():
        return None
    with meta_path.open("r", encoding="utf-8") as handle:
        meta = json.load(handle)
    if meta.get("reference_date") != reference_text:
        return None
    if Path(meta.get("path", "")) != path:
        return None
    frames: dict[str, pd.DataFrame] = {}
    for attribute, filename in _CACHE_FRAMES.items():
        file_path = cache_dir / filename
        if not file_path.exists():
            return None
        frames[attribute] = pd.read_parquet(file_path)
    return Feed(
        name=name,
        path=path,
        reference_date=reference_text,
        stops=frames["stops"],
        routes=frames["routes"],
        trips=frames["trips"],
        stop_times=frames["stop_times"],
        shapes=frames["shapes"],
        calendar=frames["calendar"],
        calendar_dates=frames["calendar_dates"],
        active_services=set(meta.get("active_services", [])),
        stop_routes=frames["stop_routes"],
        stop_metrics=frames["stop_metrics"],
        route_metrics=frames["route_metrics"],
        route_shapes=frames["route_shapes"],
        meta=meta,
    )
