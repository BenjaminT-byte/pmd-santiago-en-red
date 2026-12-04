-- ===========================================================================
-- Santiago en Red · esquema PostGIS
-- Ejecutado por `python -m pmd postgis`
-- ===========================================================================

CREATE EXTENSION IF NOT EXISTS postgis;

DROP TABLE IF EXISTS stop_edges CASCADE;
DROP TABLE IF EXISTS route_stops CASCADE;
DROP TABLE IF EXISTS routes CASCADE;
DROP TABLE IF EXISTS stops CASCADE;
DROP TABLE IF EXISTS zones CASCADE;
DROP TABLE IF EXISTS communes CASCADE;
DROP TABLE IF EXISTS hospitals CASCADE;

-- ---------------------------------------------------------------------------
-- Comunas de la Región Metropolitana
-- ---------------------------------------------------------------------------
CREATE TABLE communes (
    commune             TEXT PRIMARY KEY,
    province            TEXT,
    area_km2            DOUBLE PRECISION,
    analyzed_area_km2   DOUBLE PRECISION,
    stops               INTEGER,
    routes              INTEGER,
    trips               INTEGER,
    stop_density_km2    DOUBLE PRECISION,
    route_density_km2   DOUBLE PRECISION,
    disconnection       DOUBLE PRECISION,
    max_disconnection   DOUBLE PRECISION,
    no_400_pct          DOUBLE PRECISION,
    no_800_pct          DOUBLE PRECISION,
    no_1500_pct         DOUBLE PRECISION,
    avg_centrality      DOUBLE PRECISION,
    nearest_hospital_m  DOUBLE PRECISION,
    geom                GEOMETRY(MultiPolygon, 4326)
);

-- ---------------------------------------------------------------------------
-- Hospitales vigentes (DEIS-MINSAL)
-- ---------------------------------------------------------------------------
CREATE TABLE hospitals (
    name        TEXT PRIMARY KEY,
    commune     TEXT,
    urgency     TEXT,
    complexity  TEXT,
    lat         DOUBLE PRECISION,
    lon         DOUBLE PRECISION,
    geom        GEOMETRY(Point, 4326)
);

-- ---------------------------------------------------------------------------
-- Paraderos con métricas del grafo y acceso a hospitales
-- ---------------------------------------------------------------------------
CREATE TABLE stops (
    stop_id             TEXT PRIMARY KEY,
    stop_name           TEXT,
    stop_code           TEXT,
    commune             TEXT REFERENCES communes(commune),
    lat                 DOUBLE PRECISION,
    lon                 DOUBLE PRECISION,
    routes              INTEGER,
    trips               INTEGER,
    pagerank            DOUBLE PRECISION,
    betweenness         DOUBLE PRECISION,
    degree              INTEGER,
    community           INTEGER,
    nearest_hospital_m  DOUBLE PRECISION,
    criticality         DOUBLE PRECISION,
    geom                GEOMETRY(Point, 4326)
);

-- ---------------------------------------------------------------------------
-- Rutas y sus geometrías representativas (una por sentido)
-- ---------------------------------------------------------------------------
CREATE TABLE routes (
    route_id    TEXT,
    direction_id TEXT,
    short_name  TEXT,
    long_name   TEXT,
    route_type  INTEGER,
    color       TEXT,
    stops       INTEGER,
    trips       INTEGER,
    community   INTEGER,
    geom        GEOMETRY(MultiLineString, 4326),
    PRIMARY KEY (route_id, direction_id)
);

-- ---------------------------------------------------------------------------
-- Relación ruta → paradero
-- ---------------------------------------------------------------------------
CREATE TABLE route_stops (
    route_id        TEXT,
    stop_id         TEXT REFERENCES stops(stop_id),
    stop_sequence   INTEGER,
    trips           INTEGER,
    PRIMARY KEY (route_id, stop_id)
);

-- ---------------------------------------------------------------------------
-- Aristas del grafo paradero → paradero
-- ---------------------------------------------------------------------------
CREATE TABLE stop_edges (
    from_stop   TEXT REFERENCES stops(stop_id),
    to_stop     TEXT REFERENCES stops(stop_id),
    trips       INTEGER,
    routes      INTEGER,
    travel_time DOUBLE PRECISION,
    PRIMARY KEY (from_stop, to_stop)
);

-- ---------------------------------------------------------------------------
-- Grilla de zonas y índice de desconexión
-- ---------------------------------------------------------------------------
CREATE TABLE zones (
    cell_id             TEXT PRIMARY KEY,
    commune             TEXT,
    disconnection_score DOUBLE PRECISION,
    nearest_stop_m      DOUBLE PRECISION,
    stop_count          INTEGER,
    route_count         INTEGER,
    trips               INTEGER,
    avg_centrality      DOUBLE PRECISION,
    nearest_hospital_m  DOUBLE PRECISION,
    coverage_400        BOOLEAN,
    coverage_800        BOOLEAN,
    coverage_1500       BOOLEAN,
    access_class        TEXT,
    top_stops           TEXT,
    geom                GEOMETRY(Polygon, 4326)
);
