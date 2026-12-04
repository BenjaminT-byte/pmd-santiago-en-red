"""Rutas, constantes y parámetros del proyecto."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Directorios
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[2]

# Carga variables opcionales desde .env (Docker, credenciales, muestras).
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REFERENCE_DIR = DATA_DIR / "reference"
WEB_DIR = ROOT / "web"
WEB_DATA_DIR = WEB_DIR / "data"
DOCS_DIR = ROOT / "docs"
SQL_DIR = ROOT / "sql"
CYPHER_DIR = ROOT / "cypher"

GTFS_CURRENT_DIR = RAW_DIR / "gtfs"
GTFS_PREVIOUS_DIR = RAW_DIR / "gtfs_20260829"
GTFS_CURRENT_ZIP = RAW_DIR / "GTFS_20261114_v2.zip"
GTFS_HISTORICAL_ZIP = RAW_DIR / "2026.zip"

COMMUNES_GEOJSON = RAW_DIR / "geo" / "comunas.geojson"
HEALTH_CSV = RAW_DIR / "geo" / "establecimientos_salud.csv"

# ---------------------------------------------------------------------------
# Feed
# ---------------------------------------------------------------------------
#: Feed vigente publicado por DTPM (14-11-2026).
CURRENT_FEED_LABEL = "2026-11-14"
CURRENT_FEED_URL = "https://www.dtpm.cl/descargas/gtfs/GTFS_20261114_v2.zip"

#: Feed histórico usado para comparar (29-08-2026).
PREVIOUS_FEED_LABEL = "2026-08-29"
PREVIOUS_FEED_URL = "https://www.dtpm.cl/descargas/gtfs/2026.zip"
PREVIOUS_FEED_MEMBER = "2026/GTFS_20260829.zip"

#: Miércoles laboral representativo para calcular frecuencias.
CURRENT_REFERENCE_DATE = "2026-11-18"
PREVIOUS_REFERENCE_DATE = "2026-09-02"

COMMUNES_URL = (
    "https://raw.githubusercontent.com/fcortes/Chile-GeoJSON/master/comunas.geojson"
)
HEALTH_URL = (
    "https://datos.gob.cl/dataset/3bf4cf7c-f638-4735-9a01-f65faae4beca/"
    "resource/2c44d782-3365-44e3-aefb-2c8b8363a1bc/download/"
    "establecimientos_20261125.csv"
)

# ---------------------------------------------------------------------------
# Análisis geoespacial
# ---------------------------------------------------------------------------
#: Sistema de referencia proyectado local (UTM 19S) para distancias en metros.
CRS_WGS84 = "EPSG:4326"
CRS_UTM = "EPSG:32719"

#: Tamaño de celda de la grilla de zonas (metros).
GRID_SIZE_M = 500

#: Sólo se analizan celdas a menos de esta distancia de algún paradero.
GRID_MAX_DISTANCE_M = 4_000

#: Umbrales de cobertura peatonal.
WALK_5MIN_M = 400
WALK_10MIN_M = 800
WALK_15MIN_M = 1_500

#: Centro de referencia (Plaza de Armas, Santiago).
SANTIAGO_CENTER = (-33.4372, -70.6506)

#: Radio para calcular diversidad de rutas alrededor de una celda.
ROUTE_DIVERSITY_RADIUS_M = 400

#: Distancia usada para normalizar la brecha hospitalaria.
HOSPITAL_GAP_M = 5_000

# ---------------------------------------------------------------------------
# Grafos
# ---------------------------------------------------------------------------
BETWEENNESS_SAMPLES = int(os.getenv("PMD_BETWEENNESS_SAMPLES", "120"))
LOUVAIN_SEED = 42
TRANSFER_RADIUS_M = 300

# ---------------------------------------------------------------------------
# Pesos del índice de desconexión (deben sumar 1)
# ---------------------------------------------------------------------------
DISCONNECTION_WEIGHTS = {
    "access": 0.40,       # distancia al paradero más cercano
    "density": 0.20,      # cantidad de paraderos en la celda
    "diversity": 0.15,    # cantidad de rutas distintas
    "frequency": 0.10,    # viajes/día
    "centrality": 0.10,   # centralidad promedio del grafo
    "hospital": 0.05,     # distancia al hospital más cercano
}

# ---------------------------------------------------------------------------
# Bases de datos (opcionales)
# ---------------------------------------------------------------------------
DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://pmd:pmd@localhost:5432/pmd"
)
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "pmdpassword")
NEO4J_DATABASE = os.getenv("NEO4J_DATABASE", "neo4j")


def ensure_directories() -> None:
    """Crea los directorios de salida si no existen."""
    for directory in (
        RAW_DIR,
        PROCESSED_DIR,
        REFERENCE_DIR,
        WEB_DATA_DIR,
        DOCS_DIR,
        SQL_DIR,
        CYPHER_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)
