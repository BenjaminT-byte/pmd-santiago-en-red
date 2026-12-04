"""Análisis geoespacial: comunas, hospitales, grilla de cobertura y zonas desconectadas."""

from __future__ import annotations

import math
from typing import Any

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import LineString, box

from . import config
from .utils import (
    clamp,
    clean_text,
    percentile_rank,
    round_float,
    safe_div,
)


# ---------------------------------------------------------------------------
# Capas de referencia
# ---------------------------------------------------------------------------
def load_communes() -> gpd.GeoDataFrame:
    """Carga las comunas de la Región Metropolitana desde el GeoJSON local."""
    if not config.COMMUNES_GEOJSON.exists():
        raise FileNotFoundError(
            f"Falta {config.COMMUNES_GEOJSON}. Ejecuta `python -m pmd download`."
        )
    communes = gpd.read_file(config.COMMUNES_GEOJSON)
    communes = communes[
        communes["Region"].astype(str).str.contains("Metropolitana", na=False)
    ].copy()
    communes["name"] = communes["Comuna"].map(clean_text)
    communes = communes[["name", "Provincia", "geometry"]].rename(
        columns={"Provincia": "province"}
    )
    communes = communes.to_crs(config.CRS_WGS84)
    communes["geometry"] = communes.geometry.make_valid()
    communes = communes[~communes.geometry.is_empty & communes.geometry.notna()]
    communes = communes.drop_duplicates(subset=["name"]).reset_index(drop=True)
    return communes


def load_hospitals() -> gpd.GeoDataFrame:
    """Carga hospitales vigentes de la Región Metropolitana (DEIS-MINSAL)."""
    if not config.HEALTH_CSV.exists():
        raise FileNotFoundError(
            f"Falta {config.HEALTH_CSV}. Ejecuta `python -m pmd download`."
        )
    df = pd.read_csv(
        config.HEALTH_CSV,
        sep=";",
        encoding="utf-8",
        dtype=str,
        low_memory=False,
    )
    df = df[df["RegionGlosa"].astype(str).str.contains("Metropolitana", na=False)]
    hospitals = df[
        df["TipoEstablecimientoGlosa"].astype(str).str.contains("Hospital", na=False)
        & df["EstadoFuncionamiento"].astype(str).str.contains("Vigente", na=False)
    ].copy()
    hospitals["lat"] = pd.to_numeric(hospitals["Latitud"], errors="coerce")
    hospitals["lon"] = pd.to_numeric(hospitals["Longitud"], errors="coerce")
    hospitals = hospitals.dropna(subset=["lat", "lon"])
    hospitals["name"] = hospitals["EstablecimientoGlosa"].map(clean_text)
    hospitals["commune"] = hospitals["ComunaGlosa"].map(clean_text)
    hospitals["urgency"] = hospitals["TieneServicioUrgencia"].map(clean_text)
    hospitals["complexity"] = hospitals["NivelComplejidadEstabGlosa"].map(clean_text)
    hospitals = hospitals[
        ["name", "commune", "lat", "lon", "urgency", "complexity"]
    ].drop_duplicates(subset=["name", "lat", "lon"])
    hospitals = hospitals.reset_index(drop=True)
    return gpd.GeoDataFrame(
        hospitals,
        geometry=gpd.points_from_xy(hospitals["lon"], hospitals["lat"]),
        crs=config.CRS_WGS84,
    )


# ---------------------------------------------------------------------------
# Asignación de comunas
# ---------------------------------------------------------------------------
def assign_communes(
    stops: gpd.GeoDataFrame, communes: gpd.GeoDataFrame
) -> pd.DataFrame:
    """Asigna cada paradero a una comuna (punto dentro del polígono)."""
    stops = stops.to_crs(config.CRS_WGS84).reset_index(drop=True)
    communes = communes.to_crs(config.CRS_WGS84)
    joined = gpd.sjoin(
        stops[["stop_id", "geometry"]],
        communes[["name", "geometry"]],
        how="left",
        predicate="within",
    )
    joined = joined.drop_duplicates(subset=["stop_id"])
    joined = joined.rename(columns={"name": "commune"})
    joined["commune"] = joined["commune"].fillna("Sin comuna")

    missing = joined["commune"].eq("Sin comuna")
    if missing.any():
        missing_ids = set(joined.loc[missing, "stop_id"])
        # La distancia debe calcularse en un CRS proyectado (metros), no en grados.
        stops_utm = stops.to_crs(config.CRS_UTM)
        communes_utm = communes.to_crs(config.CRS_UTM)
        nearest = gpd.sjoin_nearest(
            stops_utm.loc[
                stops_utm["stop_id"].isin(missing_ids), ["stop_id", "geometry"]
            ],
            communes_utm[["name", "geometry"]],
            how="left",
            distance_col="_distance",
        )
        nearest = nearest.drop_duplicates(subset=["stop_id"])
        mapping = dict(zip(nearest["stop_id"], nearest["name"]))
        joined.loc[missing, "commune"] = joined.loc[missing, "stop_id"].map(mapping)
        joined["commune"] = joined["commune"].fillna("Sin comuna")

    return joined[["stop_id", "commune"]]


# ---------------------------------------------------------------------------
# Acceso a hospitales y criticidad
# ---------------------------------------------------------------------------
def compute_stop_access(
    stops_utm: gpd.GeoDataFrame,
    hospitals_utm: gpd.GeoDataFrame,
    centrality: pd.DataFrame,
) -> pd.DataFrame:
    """Distancia al hospital más cercano y score de criticidad por paradero."""
    hospital_coords = np.column_stack(
        [hospitals_utm.geometry.x.to_numpy(), hospitals_utm.geometry.y.to_numpy()]
    )
    stop_coords = np.column_stack(
        [stops_utm.geometry.x.to_numpy(), stops_utm.geometry.y.to_numpy()]
    )
    tree = cKDTree(hospital_coords)
    distances, indices = tree.query(stop_coords, k=1)
    hospital_names = hospitals_utm["name"].to_numpy()

    access = pd.DataFrame(
        {
            "stop_id": stops_utm["stop_id"].to_numpy(),
            "nearest_hospital_m": np.round(distances, 1),
            "nearest_hospital_name": hospital_names[indices],
        }
    )
    if "commune" in stops_utm.columns:
        access["commune"] = stops_utm["commune"].to_numpy()
    else:
        access["commune"] = "Sin comuna"
    access = access.merge(centrality, on="stop_id", how="left")
    for column in ("degree", "weighted_degree", "pagerank", "betweenness", "clustering"):
        if column not in access.columns:
            access[column] = 0.0
        access[column] = pd.to_numeric(access[column], errors="coerce").fillna(0.0)
    access["community"] = access.get("community", 0).fillna(0).astype(int)

    access["centrality_pct"] = percentile_rank(access["pagerank"])
    access["hospital_pct"] = percentile_rank(access["nearest_hospital_m"])
    access["criticality"] = (
        0.60 * access["centrality_pct"] + 0.40 * access["hospital_pct"]
    )
    access["criticality"] = (access["criticality"] * 100).round(2)
    access["criticality_rank"] = access["criticality"].rank(
        ascending=False, method="min"
    ).astype(int)
    return access


# ---------------------------------------------------------------------------
# Grilla de zonas
# ---------------------------------------------------------------------------
def build_zones(
    stops_utm: gpd.GeoDataFrame,
    communes_utm: gpd.GeoDataFrame,
    hospitals_utm: gpd.GeoDataFrame,
    centrality: pd.DataFrame,
    stop_routes: pd.DataFrame,
    stop_metrics: pd.DataFrame,
    *,
    cell_size: int = config.GRID_SIZE_M,
    max_distance: int = config.GRID_MAX_DISTANCE_M,
) -> gpd.GeoDataFrame:
    """Construye una grilla regular de celdas y calcula su índice de desconexión.

    La grilla se restringe a la Región Metropolitana y a celdas a menos de
    ``max_distance`` metros de algún paradero.
    """
    minx, miny, maxx, maxy = stops_utm.total_bounds
    xmin = math.floor(minx / cell_size) * cell_size
    ymin = math.floor(miny / cell_size) * cell_size
    xmax = math.ceil(maxx / cell_size) * cell_size
    ymax = math.ceil(maxy / cell_size) * cell_size

    xs = np.arange(xmin, xmax + cell_size, cell_size)
    ys = np.arange(ymin, ymax + cell_size, cell_size)
    xx, yy = np.meshgrid(xs, ys)
    centers_x = (xx + cell_size / 2).ravel()
    centers_y = (yy + cell_size / 2).ravel()

    stop_coords = np.column_stack(
        [stops_utm.geometry.x.to_numpy(), stops_utm.geometry.y.to_numpy()]
    )
    stop_tree = cKDTree(stop_coords)
    center_points = np.column_stack([centers_x, centers_y])
    dist_to_stop, _ = stop_tree.query(center_points, k=1)

    commune_union = communes_utm.geometry.union_all()
    inside_rm = shapely.contains_xy(commune_union, centers_x, centers_y)
    keep = (dist_to_stop <= max_distance) & inside_rm

    centers_x = centers_x[keep]
    centers_y = centers_y[keep]
    dist_to_stop = dist_to_stop[keep]

    # Identificadores estables a partir de la esquina inferior izquierda.
    ix = np.floor((centers_x - cell_size / 2 - xmin) / cell_size).astype(int)
    iy = np.floor((centers_y - cell_size / 2 - ymin) / cell_size).astype(int)
    cell_ids = np.array([f"C{a}_{b}" for a, b in zip(ix, iy)])

    cells = gpd.GeoDataFrame(
        {
            "cell_id": cell_ids,
            "center_x": centers_x,
            "center_y": centers_y,
            "centroid_stop_m": dist_to_stop,
        },
        geometry=[box(cx - cell_size / 2, cy - cell_size / 2, cx + cell_size / 2, cy + cell_size / 2)
                  for cx, cy in zip(centers_x, centers_y)],
        crs=config.CRS_UTM,
    )

    # Comuna de cada celda (por centroide).
    centroids = gpd.GeoDataFrame(
        {"cell_id": cell_ids},
        geometry=gpd.points_from_xy(centers_x, centers_y),
        crs=config.CRS_UTM,
    )
    commune_join = gpd.sjoin(
        centroids, communes_utm[["name", "geometry"]], how="left", predicate="within"
    ).drop_duplicates(subset=["cell_id"])
    commune_map = dict(zip(commune_join["cell_id"], commune_join["name"]))
    cells["commune"] = cells["cell_id"].map(commune_map).fillna("Sin comuna")

    # Asignación de paraderos a celdas.
    stops = stops_utm.copy()
    stops["cell_id"] = [
        f"C{int(math.floor((x - xmin) / cell_size))}_{int(math.floor((y - ymin) / cell_size))}"
        for x, y in zip(stops.geometry.x, stops.geometry.y)
    ]

    stop_count = stops.groupby("cell_id").size().rename("stop_count")
    trips = (
        stops[["stop_id", "cell_id"]]
        .merge(stop_metrics[["stop_id", "trips", "routes"]], on="stop_id", how="left")
        .groupby("cell_id", as_index=True)
        .agg(trips=("trips", "sum"), stop_routes=("routes", "max"))
    )

    routes_by_cell = (
        stops[["stop_id", "cell_id"]]
        .merge(stop_routes[["stop_id", "route_id"]], on="stop_id", how="left")
        .groupby("cell_id")["route_id"]
        .nunique()
        .rename("route_count")
    )

    centrality_small = centrality[["stop_id", "pagerank", "betweenness", "degree"]]
    centrality_by_cell = (
        stops[["stop_id", "cell_id"]]
        .merge(centrality_small, on="stop_id", how="left")
        .groupby("cell_id")
        .agg(
            avg_centrality=("pagerank", "mean"),
            max_centrality=("pagerank", "max"),
            avg_betweenness=("betweenness", "mean"),
            avg_degree=("degree", "mean"),
        )
    )

    # Top paraderos por celda (para tooltips del mapa).
    top_stops = (
        stops[["stop_id", "stop_name", "cell_id"]]
        .merge(
            centrality_small.rename(columns={"pagerank": "_pagerank"}),
            on="stop_id",
            how="left",
        )
        .sort_values(["cell_id", "_pagerank"], ascending=[True, False])
        .groupby("cell_id")["stop_name"]
        .apply(lambda values: " · ".join(list(dict.fromkeys(values))[:3]))
        .rename("top_stops")
    )

    cells = cells.merge(stop_count.reset_index(), on="cell_id", how="left")
    cells = cells.merge(trips.reset_index(), on="cell_id", how="left")
    cells = cells.merge(routes_by_cell.reset_index(), on="cell_id", how="left")
    cells = cells.merge(centrality_by_cell.reset_index(), on="cell_id", how="left")
    cells = cells.merge(top_stops.reset_index(), on="cell_id", how="left")

    for column in ("stop_count", "trips", "route_count", "stop_routes"):
        cells[column] = cells[column].fillna(0).astype(int)
    for column in ("avg_centrality", "max_centrality", "avg_betweenness", "avg_degree"):
        cells[column] = cells[column].fillna(0.0).astype(float)
    cells["top_stops"] = cells["top_stops"].fillna("")

    # Distancia al paradero más cercano desde el centroide y desde la celda.
    cells["nearest_stop_m"] = np.where(
        cells["stop_count"] > 0, 0.0, cells["centroid_stop_m"]
    ).round(1)

    # Hospital más cercano.
    hospital_coords = np.column_stack(
        [hospitals_utm.geometry.x.to_numpy(), hospitals_utm.geometry.y.to_numpy()]
    )
    hospital_tree = cKDTree(hospital_coords)
    hospital_dist, hospital_idx = hospital_tree.query(
        np.column_stack([cells["center_x"], cells["center_y"]]), k=1
    )
    cells["nearest_hospital_m"] = np.round(hospital_dist, 1)
    cells["nearest_hospital_name"] = hospitals_utm["name"].to_numpy()[hospital_idx]

    # Distancia al centro de Santiago.
    center = gpd.GeoSeries(
        [shapely.Point(config.SANTIAGO_CENTER[1], config.SANTIAGO_CENTER[0])],
        crs=config.CRS_WGS84,
    ).to_crs(config.CRS_UTM).iloc[0]
    cells["dist_center_km"] = (
        np.hypot(cells["center_x"] - center.x, cells["center_y"] - center.y) / 1000
    ).round(2)

    # Componentes normalizados del índice (0 = buena cobertura, 1 = desconexión).
    p95_centrality = max(float(cells["avg_centrality"].quantile(0.95)), 1e-12)
    cells["s_access"] = np.clip(cells["nearest_stop_m"] / config.WALK_15MIN_M, 0, 1)
    cells["s_density"] = 1 - np.clip(cells["stop_count"] / 8.0, 0, 1)
    cells["s_diversity"] = 1 - np.clip(cells["route_count"] / 10.0, 0, 1)
    cells["s_frequency"] = 1 - np.clip(cells["trips"] / 500.0, 0, 1)
    cells["s_centrality"] = 1 - np.clip(cells["avg_centrality"] / p95_centrality, 0, 1)
    cells["s_hospital"] = np.clip(
        cells["nearest_hospital_m"] / config.HOSPITAL_GAP_M, 0, 1
    )

    weights = config.DISCONNECTION_WEIGHTS
    cells["disconnection_score"] = (
        100
        * (
            weights["access"] * cells["s_access"]
            + weights["density"] * cells["s_density"]
            + weights["diversity"] * cells["s_diversity"]
            + weights["frequency"] * cells["s_frequency"]
            + weights["centrality"] * cells["s_centrality"]
            + weights["hospital"] * cells["s_hospital"]
        )
    ).round(1)

    cells["coverage_400"] = cells["nearest_stop_m"] <= config.WALK_5MIN_M
    cells["coverage_800"] = cells["nearest_stop_m"] <= config.WALK_10MIN_M
    cells["coverage_1500"] = cells["nearest_stop_m"] <= config.WALK_15MIN_M

    def access_class(distance: float) -> str:
        if distance <= config.WALK_5MIN_M:
            return "Cubierta (≤400 m)"
        if distance <= config.WALK_10MIN_M:
            return "Cobertura media (400–800 m)"
        if distance <= config.WALK_15MIN_M:
            return "Baja cobertura (800–1500 m)"
        return "Sin cobertura (>1500 m)"

    cells["access_class"] = cells["nearest_stop_m"].map(access_class)
    cells["area_km2"] = round((cell_size / 1000) ** 2, 4)
    cells["stop_density_km2"] = (cells["stop_count"] / cells["area_km2"]).round(1)
    cells["route_density_km2"] = (cells["route_count"] / cells["area_km2"]).round(1)

    # Centroides en WGS84 para tooltips y exportación.
    centroids_wgs = cells.geometry.centroid.to_crs(config.CRS_WGS84)
    cells["lat"] = centroids_wgs.y.round(6)
    cells["lon"] = centroids_wgs.x.round(6)

    return cells.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Estadísticas por comuna
# ---------------------------------------------------------------------------
def compute_commune_stats(
    communes: gpd.GeoDataFrame,
    stops: gpd.GeoDataFrame,
    zones: gpd.GeoDataFrame,
    stop_routes: pd.DataFrame,
    stop_metrics: pd.DataFrame,
    centrality: pd.DataFrame,
) -> gpd.GeoDataFrame:
    """Métricas agregadas por comuna: densidad, rutas y desconexión."""
    communes_utm = communes.to_crs(config.CRS_UTM).copy()
    communes_utm["area_km2"] = (communes_utm.geometry.area / 1_000_000).round(2)

    stops_commune = stops[["stop_id", "commune"]].copy()
    stop_agg = (
        stops_commune.groupby("commune")
        .size()
        .rename("stops")
        .to_frame()
    )
    route_agg = (
        stops_commune.merge(stop_routes[["stop_id", "route_id"]], on="stop_id", how="left")
        .groupby("commune")["route_id"]
        .nunique()
        .rename("routes")
    )
    trip_agg = (
        stops_commune.merge(stop_metrics[["stop_id", "trips"]], on="stop_id", how="left")
        .groupby("commune")["trips"]
        .sum()
        .rename("trips")
    )
    centrality_agg = (
        stops_commune.merge(
            centrality[["stop_id", "pagerank"]], on="stop_id", how="left"
        )
        .groupby("commune")["pagerank"]
        .mean()
        .rename("avg_centrality")
    )

    zone_agg = (
        zones.groupby("commune")
        .agg(
            zone_count=("cell_id", "size"),
            zone_area_km2=("area_km2", "sum"),
            disconnection=("disconnection_score", "mean"),
            max_disconnection=("disconnection_score", "max"),
            no_400=("coverage_400", lambda values: float((~values).mean())),
            no_800=("coverage_800", lambda values: float((~values).mean())),
            no_1500=("coverage_1500", lambda values: float((~values).mean())),
            nearest_hospital_m=("nearest_hospital_m", "mean"),
        )
        .reset_index()
    )

    stats = (
        communes[["name", "province", "geometry"]]
        .rename(columns={"name": "commune"})
        .merge(stop_agg, left_on="commune", right_index=True, how="left")
        .merge(route_agg, left_on="commune", right_index=True, how="left")
        .merge(trip_agg, left_on="commune", right_index=True, how="left")
        .merge(centrality_agg, left_on="commune", right_index=True, how="left")
        .merge(zone_agg, on="commune", how="left")
    )
    stats["area_km2"] = stats["commune"].map(
        dict(zip(communes_utm["name"], communes_utm["area_km2"]))
    )
    stats["analyzed_area_km2"] = stats["zone_area_km2"].fillna(0.0)
    for column in ("stops", "routes", "trips", "zone_count"):
        stats[column] = stats[column].fillna(0).astype(int)
    for column in (
        "avg_centrality",
        "disconnection",
        "max_disconnection",
        "no_400",
        "no_800",
        "no_1500",
        "nearest_hospital_m",
    ):
        stats[column] = pd.to_numeric(stats[column], errors="coerce")

    # Las comunas sin celdas dentro del área analizada no tienen evidencia
    # suficiente: se marcan como sin datos en vez de asignarles desconexión 0.
    stats["has_zones"] = stats["zone_count"] > 0
    no_data_columns = (
        "disconnection",
        "max_disconnection",
        "no_400",
        "no_800",
        "no_1500",
        "nearest_hospital_m",
    )
    stats.loc[~stats["has_zones"], list(no_data_columns)] = np.nan

    stats["stop_density_km2"] = (
        stats["stops"] / stats["area_km2"].replace(0, np.nan)
    ).fillna(0).round(2)
    stats["route_density_km2"] = (
        stats["routes"] / stats["area_km2"].replace(0, np.nan)
    ).fillna(0).round(2)
    stats["no_400_pct"] = (stats["no_400"] * 100).round(1)
    stats["no_800_pct"] = (stats["no_800"] * 100).round(1)
    stats["no_1500_pct"] = (stats["no_1500"] * 100).round(1)
    stats["disconnection"] = stats["disconnection"].round(1)
    stats["max_disconnection"] = stats["max_disconnection"].round(1)
    stats["avg_centrality"] = stats["avg_centrality"].round(6)
    stats["nearest_hospital_m"] = stats["nearest_hospital_m"].round(0)

    return gpd.GeoDataFrame(stats, geometry="geometry", crs=config.CRS_WGS84)


# ---------------------------------------------------------------------------
# Conectividad peatonal (para Neo4j)
# ---------------------------------------------------------------------------
def build_transfer_edges(
    stops_utm: gpd.GeoDataFrame, radius_m: int = config.TRANSFER_RADIUS_M
) -> pd.DataFrame:
    """Pares de paraderos a menos de ``radius_m`` metros (transbordo peatonal)."""
    coords = np.column_stack(
        [stops_utm.geometry.x.to_numpy(), stops_utm.geometry.y.to_numpy()]
    )
    tree = cKDTree(coords)
    pairs = tree.query_pairs(r=radius_m, output_type="ndarray")
    if len(pairs) == 0:
        return pd.DataFrame(columns=["from_stop", "to_stop", "distance_m"])
    stop_ids = stops_utm["stop_id"].to_numpy()
    distances = np.linalg.norm(coords[pairs[:, 0]] - coords[pairs[:, 1]], axis=1)
    return pd.DataFrame(
        {
            "from_stop": stop_ids[pairs[:, 0]],
            "to_stop": stop_ids[pairs[:, 1]],
            "distance_m": np.round(distances, 1),
        }
    )


# ---------------------------------------------------------------------------
# Geometrías de recorridos
# ---------------------------------------------------------------------------
def build_shape_geometries(feed, tolerance: float = 0.00015) -> dict[str, LineString]:
    """Construye y simplifica una LineString por ``shape_id``."""
    geometries: dict[str, LineString] = {}
    if feed.shapes.empty:
        return geometries
    for shape_id, group in feed.shapes.groupby("shape_id", sort=False):
        coords = list(zip(group["shape_pt_lon"], group["shape_pt_lat"]))
        # Elimina puntos consecutivos duplicados.
        deduped = [coords[0]]
        for point in coords[1:]:
            if point != deduped[-1]:
                deduped.append(point)
        if len(deduped) < 2:
            continue
        try:
            line = LineString(deduped)
            if tolerance:
                line = line.simplify(tolerance, preserve_topology=False)
            geometries[str(shape_id)] = line
        except Exception:
            continue
    return geometries


def route_shape_lengths_km(
    geometries: dict[str, LineString], route_shapes: pd.DataFrame
) -> pd.DataFrame:
    """Longitud aproximada en km de la geometría representativa de cada ruta."""
    if route_shapes.empty:
        return pd.DataFrame(columns=["route_id", "direction_id", "length_km"])
    rows: list[dict[str, Any]] = []
    for row in route_shapes.itertuples():
        line = geometries.get(str(row.shape_id))
        if line is None:
            continue
        # Longitud geodésica aproximada usando proyección UTM local.
        series = gpd.GeoSeries([line], crs=config.CRS_WGS84).to_crs(config.CRS_UTM)
        length_km = float(series.length.iloc[0]) / 1000
        rows.append(
            {
                "route_id": row.route_id,
                "direction_id": str(row.direction_id),
                "length_km": round(length_km, 2),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Utilidades de exportación
# ---------------------------------------------------------------------------
def zone_reasons(row: pd.Series, limit: int = 2) -> str:
    """Explica brevemente por qué una zona tiene un score alto."""
    components = {
        "lejanía a paraderos": float(row.get("s_access", 0)),
        "baja densidad de paraderos": float(row.get("s_density", 0)),
        "poca diversidad de rutas": float(row.get("s_diversity", 0)),
        "baja frecuencia": float(row.get("s_frequency", 0)),
        "baja centralidad": float(row.get("s_centrality", 0)),
        "lejanía a hospitales": float(row.get("s_hospital", 0)),
    }
    ordered = sorted(components.items(), key=lambda item: item[1], reverse=True)
    return " · ".join(f"{name} ({value:.0%})" for name, value in ordered[:limit])


def summarize_zones(zones: gpd.GeoDataFrame, top_n: int = 30) -> list[dict[str, Any]]:
    """Top de zonas desconectadas listas para el dashboard."""
    top = zones.sort_values("disconnection_score", ascending=False).head(top_n)
    rows: list[dict[str, Any]] = []
    for _, row in top.iterrows():
        rows.append(
            {
                "cell_id": row["cell_id"],
                "commune": row["commune"],
                "score": round_float(row["disconnection_score"], 1),
                "nearest_stop_m": round_float(row["nearest_stop_m"], 0),
                "stop_count": int(row["stop_count"]),
                "route_count": int(row["route_count"]),
                "trips": int(row["trips"]),
                "nearest_hospital_m": round_float(row["nearest_hospital_m"], 0),
                "access_class": row["access_class"],
                "reasons": zone_reasons(row),
                "top_stops": row["top_stops"],
                "lat": round_float(row.get("lat"), 6),
                "lon": round_float(row.get("lon"), 6),
            }
        )
    return rows


def summarize_communes(communes: gpd.GeoDataFrame, top_n: int = 60) -> list[dict[str, Any]]:
    """Lista de comunas con métricas para tablas del dashboard."""
    ordered = communes.sort_values(
        "disconnection", ascending=False, na_position="last"
    ).head(top_n)
    rows: list[dict[str, Any]] = []
    for _, row in ordered.iterrows():
        rows.append(
            {
                "commune": row["commune"],
                "province": row.get("province", ""),
                "area_km2": round_float(row["area_km2"], 2),
                "analyzed_area_km2": round_float(row.get("analyzed_area_km2"), 2),
                "stops": int(row["stops"]),
                "routes": int(row["routes"]),
                "trips": int(row["trips"]),
                "stop_density_km2": round_float(row["stop_density_km2"], 2),
                "route_density_km2": round_float(row["route_density_km2"], 2),
                "zone_count": int(row.get("zone_count", 0)),
                "has_zones": bool(row.get("has_zones", False)),
                "disconnection": round_float(row["disconnection"], 1),
                "max_disconnection": round_float(row["max_disconnection"], 1),
                "no_400_pct": round_float(row["no_400_pct"], 1),
                "no_800_pct": round_float(row["no_800_pct"], 1),
                "no_1500_pct": round_float(row["no_1500_pct"], 1),
                "avg_centrality": round_float(row["avg_centrality"], 6),
                "nearest_hospital_m": round_float(row["nearest_hospital_m"], 0),
            }
        )
    return rows


def coverage_summary(zones: gpd.GeoDataFrame) -> dict[str, Any]:
    """Indicadores globales de cobertura de la red."""
    total_area = float(zones["area_km2"].sum())
    no_400 = float(zones.loc[~zones["coverage_400"], "area_km2"].sum())
    no_800 = float(zones.loc[~zones["coverage_800"], "area_km2"].sum())
    no_1500 = float(zones.loc[~zones["coverage_1500"], "area_km2"].sum())
    return {
        "area_km2": round(total_area, 1),
        "coverage_400_pct": round(100 * (1 - safe_div(no_400, total_area)), 1),
        "coverage_800_pct": round(100 * (1 - safe_div(no_800, total_area)), 1),
        "coverage_1500_pct": round(100 * (1 - safe_div(no_1500, total_area)), 1),
        "area_no_400_km2": round(no_400, 1),
        "area_no_800_km2": round(no_800, 1),
        "area_no_1500_km2": round(no_1500, 1),
        "zones_total": int(len(zones)),
        "zones_high": int((zones["disconnection_score"] >= 60).sum()),
        "zones_very_high": int((zones["disconnection_score"] >= 80).sum()),
        "mean_score": round(float(zones["disconnection_score"].mean()), 1),
    }
