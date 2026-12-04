-- ===========================================================================
-- Consultas de análisis · Santiago en Red
-- Ejecutar con: psql "$DATABASE_URL" -f sql/03_analysis.sql
-- ===========================================================================

-- ---------------------------------------------------------------------------
-- 0. Resumen general
-- ---------------------------------------------------------------------------
SELECT
    (SELECT count(*) FROM stops)     AS paraderos,
    (SELECT count(*) FROM routes)    AS geometrias_ruta,
    (SELECT count(*) FROM route_stops) AS pares_ruta_paradero,
    (SELECT count(*) FROM stop_edges) AS aristas_grafo,
    (SELECT count(*) FROM zones)     AS celdas,
    (SELECT count(*) FROM communes)  AS comunas,
    (SELECT count(*) FROM hospitals) AS hospitales;

-- ---------------------------------------------------------------------------
-- 1. Densidad de paraderos por comuna y diversidad de rutas
--    Responde: ¿qué comunas concentran más paraderos por km² y rutas?
-- ---------------------------------------------------------------------------
SELECT
    c.commune,
    c.area_km2,
    c.stops,
    c.routes,
    ROUND(c.stop_density_km2::numeric, 2)  AS paraderos_por_km2,
    ROUND(c.route_density_km2::numeric, 2) AS rutas_por_km2,
    ROUND(c.disconnection::numeric, 1)     AS indice_desconexion
FROM communes c
ORDER BY c.stop_density_km2 DESC
LIMIT 15;

-- ---------------------------------------------------------------------------
-- 2. Cobertura peatonal por comuna
--    % de las celdas analizadas (a ≤4 km de un paradero) que quedan a más de
--    400 / 800 / 1500 m de uno.
-- ---------------------------------------------------------------------------
SELECT
    commune,
    ROUND(area_km2::numeric, 1) AS area_km2,
    ROUND(analyzed_area_km2::numeric, 1) AS area_analizada_km2,
    stops,
    ROUND(no_400_pct::numeric, 1)  AS sin_cobertura_400m_pct,
    ROUND(no_800_pct::numeric, 1)  AS sin_cobertura_800m_pct,
    ROUND(no_1500_pct::numeric, 1) AS sin_cobertura_1500m_pct,
    ROUND(disconnection::numeric, 1) AS indice_desconexion
FROM communes
WHERE stops > 0
ORDER BY disconnection DESC NULLS LAST
LIMIT 15;

-- ---------------------------------------------------------------------------
-- 3. Zonas más desconectadas de los paraderos (grilla de 500 m)
--    Requerimiento adicional del proyecto.
-- ---------------------------------------------------------------------------
SELECT
    z.cell_id,
    z.commune,
    ROUND(z.disconnection_score::numeric, 1) AS score,
    z.access_class,
    ROUND(z.nearest_stop_m::numeric, 0)      AS paradero_mas_cercano_m,
    z.stop_count,
    z.route_count,
    z.trips,
    ROUND(z.nearest_hospital_m::numeric, 0)  AS hospital_mas_cercano_m,
    z.top_stops
FROM zones z
ORDER BY z.disconnection_score DESC
LIMIT 25;

-- ---------------------------------------------------------------------------
-- 4. Paraderos de alta centralidad lejos de hospitales (cruce de familias)
--    Responde: ¿qué paraderos centrales están geográficamente alejados de
--    servicios públicos clave?
-- ---------------------------------------------------------------------------
SELECT
    s.stop_name,
    s.commune,
    s.routes,
    s.trips,
    ROUND(s.pagerank::numeric, 6)       AS pagerank,
    ROUND(s.betweenness::numeric, 6)    AS betweenness,
    ROUND(s.nearest_hospital_m::numeric, 0) AS hospital_mas_cercano_m,
    ROUND(s.criticality::numeric, 1)    AS criticidad
FROM stops s
WHERE s.pagerank > 0
ORDER BY s.criticality DESC
LIMIT 25;

-- ---------------------------------------------------------------------------
-- 5. Rutas que más paraderos comparten (proyección del grafo de rutas)
--    Responde: ¿qué recorridos forman clusters redundantes?
-- ---------------------------------------------------------------------------
SELECT
    a.route_id AS ruta_a,
    b.route_id AS ruta_b,
    count(*)   AS paraderos_compartidos
FROM route_stops a
JOIN route_stops b
  ON a.stop_id = b.stop_id
 AND a.route_id < b.route_id
GROUP BY a.route_id, b.route_id
ORDER BY paraderos_compartidos DESC
LIMIT 25;

-- ---------------------------------------------------------------------------
-- 6. Comunidades de rutas calculadas en Neo4j (cargadas en routes.community)
-- ---------------------------------------------------------------------------
SELECT
    community,
    count(DISTINCT route_id) AS rutas,
    sum(stops)               AS paraderos_totales,
    sum(trips)               AS viajes_totales
FROM routes
GROUP BY community
ORDER BY rutas DESC;

-- ---------------------------------------------------------------------------
-- 7. Paraderos con más rutas directas
-- ---------------------------------------------------------------------------
SELECT
    stop_name,
    commune,
    routes,
    trips,
    ROUND(pagerank::numeric, 6) AS pagerank
FROM stops
ORDER BY routes DESC, trips DESC
LIMIT 20;

-- ---------------------------------------------------------------------------
-- 8. Hospital más cercano a un paradero usando KNN de PostGIS
--    (reemplaza el stop_id de ejemplo)
-- ---------------------------------------------------------------------------
SELECT
    s.stop_name,
    h.name AS hospital,
    ROUND(ST_Distance(s.geom::geography, h.geom::geography)::numeric, 0) AS metros
FROM stops s
CROSS JOIN LATERAL (
    SELECT h.name, h.geom
    FROM hospitals h
    ORDER BY h.geom <-> s.geom
    LIMIT 1
) h
WHERE s.stop_id = 'PD1641';

-- ---------------------------------------------------------------------------
-- 9. Zonas desconectadas dentro de 5 km del centro de Santiago
--    (útil para distinguir periferia urbana de zonas rurales)
-- ---------------------------------------------------------------------------
WITH centro AS (
    SELECT ST_SetSRID(ST_MakePoint(-70.6506, -33.4372), 4326) AS geom
)
SELECT
    z.cell_id,
    z.commune,
    ROUND(z.disconnection_score::numeric, 1) AS score,
    ROUND(z.nearest_stop_m::numeric, 0)      AS paradero_m,
    z.route_count
FROM zones z, centro c
WHERE ST_DWithin(z.geom::geography, c.geom::geography, 5000)
ORDER BY z.disconnection_score DESC
LIMIT 25;

-- ---------------------------------------------------------------------------
-- 10. Brecha de cobertura: área analizada sin paradero a 400 m por comuna
-- ---------------------------------------------------------------------------
SELECT
    commune,
    ROUND((analyzed_area_km2 * no_400_pct / 100)::numeric, 1) AS km2_sin_cobertura_400m,
    ROUND((analyzed_area_km2 * no_800_pct / 100)::numeric, 1) AS km2_sin_cobertura_800m,
    stops
FROM communes
WHERE stops > 0 AND analyzed_area_km2 > 0
ORDER BY km2_sin_cobertura_400m DESC
LIMIT 15;
