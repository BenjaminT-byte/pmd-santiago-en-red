// ===========================================================================
// Consultas de análisis · Santiago en Red
// Ejecutar en Neo4j Browser o con cypher-shell.
// ===========================================================================

// ---------------------------------------------------------------------------
// 1. Resumen del grafo
// ---------------------------------------------------------------------------
MATCH (s:Stop)
RETURN count(s) AS paraderos;

MATCH ()-[r:NEXT]->()
RETURN count(r) AS aristas_next;

MATCH ()-[r:STOPS_AT]->()
RETURN count(r) AS relaciones_ruta_paradero;

MATCH ()-[r:TRANSFER]->()
RETURN count(r) AS transbordos_peatonales;

// ---------------------------------------------------------------------------
// 2. Top paraderos por PageRank y betweenness
// ---------------------------------------------------------------------------
MATCH (s:Stop)
RETURN s.name AS paradero,
       s.commune AS comuna,
       s.routes AS rutas,
       round(s.pagerank, 6) AS pagerank,
       round(s.betweenness, 6) AS betweenness,
       s.degree AS grado
ORDER BY s.pagerank DESC
LIMIT 25;

// ---------------------------------------------------------------------------
// 3. Paraderos de alta centralidad lejos de hospitales
//    Cruce grafo + geoespacial.
// ---------------------------------------------------------------------------
MATCH (s:Stop)
WHERE s.pagerank > 0
RETURN s.name AS paradero,
       s.commune AS comuna,
       s.routes AS rutas,
       round(s.pagerank, 6) AS pagerank,
       round(s.nearest_hospital_m, 0) AS hospital_m,
       s.nearest_hospital_name AS hospital,
       round(s.criticality, 1) AS criticidad
ORDER BY s.criticality DESC
LIMIT 25;

// ---------------------------------------------------------------------------
// 4. Zonas más desconectadas
// ---------------------------------------------------------------------------
MATCH (z:Zone)
RETURN z.cell_id AS zona,
       z.commune AS comuna,
       z.score AS score,
       z.nearest_stop_m AS paradero_m,
       z.stop_count AS paraderos,
       z.route_count AS rutas,
       z.trips AS viajes
ORDER BY z.score DESC
LIMIT 25;

// ---------------------------------------------------------------------------
// 5. Comunidades de paraderos detectadas con Louvain
// ---------------------------------------------------------------------------
MATCH (s:Stop)
RETURN s.community AS comunidad,
       count(*) AS paraderos,
       round(avg(s.pagerank), 6) AS pagerank_promedio,
       collect(s.name)[0..5] AS ejemplos
ORDER BY paraderos DESC;

// ---------------------------------------------------------------------------
// 6. Comunidades de rutas (proyección por paraderos compartidos)
// ---------------------------------------------------------------------------
MATCH (r:Route)
RETURN r.community AS comunidad,
       count(*) AS rutas,
       sum(r.stops) AS paraderos_totales,
       collect(r.short_name)[0..10] AS ejemplos
ORDER BY rutas DESC;

// ---------------------------------------------------------------------------
// 7. Rutas que comparten paraderos con una ruta dada
//    (reemplazar $route_id)
// ---------------------------------------------------------------------------
MATCH (r:Route {route_id: $route_id})-[:STOPS_AT]->(s:Stop)<-[:STOPS_AT]-(other:Route)
WHERE other <> r
RETURN other.route_id AS ruta,
       other.short_name AS nombre,
       count(DISTINCT s) AS paraderos_compartidos
ORDER BY paraderos_compartidos DESC
LIMIT 20;

// ---------------------------------------------------------------------------
// 8. Camino más corto entre dos paraderos (red de buses)
//    (reemplazar $from_stop y $to_stop)
// ---------------------------------------------------------------------------
MATCH (a:Stop {stop_id: $from_stop}), (b:Stop {stop_id: $to_stop})
MATCH p = shortestPath((a)-[:NEXT*..30]-(b))
RETURN [n IN nodes(p) | n.name] AS paraderos,
       [r IN relationships(p) | r.trips] AS viajes_por_tramo,
       length(p) AS saltos;

// ---------------------------------------------------------------------------
// 9. Camino más corto permitiendo transbordo peatonal
// ---------------------------------------------------------------------------
MATCH (a:Stop {stop_id: $from_stop}), (b:Stop {stop_id: $to_stop})
MATCH p = shortestPath((a)-[:NEXT|TRANSFER*..40]-(b))
RETURN [n IN nodes(p) | n.name] AS paraderos,
       length(p) AS saltos;

// ---------------------------------------------------------------------------
// 10. Paraderos con transbordo peatonal a menos de 300 m
// ---------------------------------------------------------------------------
MATCH (s:Stop)-[t:TRANSFER]->(other:Stop)
RETURN s.name AS paradero,
       other.name AS paradero_cercano,
       t.distance_m AS distancia_m
ORDER BY t.distance_m ASC
LIMIT 25;

// ---------------------------------------------------------------------------
// 11. Rutas que pasan por una zona desconectada
// ---------------------------------------------------------------------------
MATCH (z:Zone {cell_id: $cell_id})<-[:IN_ZONE]-(s:Stop)<-[:STOPS_AT]-(r:Route)
RETURN z.cell_id AS zona,
       z.commune AS comuna,
       z.score AS score,
       r.route_id AS ruta,
       r.short_name AS nombre,
       collect(s.name)[0..5] AS paraderos
ORDER BY z.score DESC
LIMIT 25;

// ---------------------------------------------------------------------------
// 12. Centralidad con GDS (requiere plugin Graph Data Science)
// ---------------------------------------------------------------------------
// CALL gds.graph.project(
//   'red_movilidad',
//   'Stop',
//   { NEXT: { orientation: 'UNDIRECTED', properties: ['trips'] } }
// );
//
// CALL gds.pageRank.stream('red_movilidad', { relationshipWeightProperty: 'trips' })
// YIELD nodeId, score
// RETURN gds.util.asNode(nodeId).name AS paradero, score
// ORDER BY score DESC LIMIT 25;
//
// CALL gds.betweenness.stream('red_movilidad')
// YIELD nodeId, score
// RETURN gds.util.asNode(nodeId).name AS paradero, score
// ORDER BY score DESC LIMIT 25;
