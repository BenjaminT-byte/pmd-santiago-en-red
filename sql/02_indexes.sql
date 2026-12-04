-- ===========================================================================
-- Índices espaciales y de análisis
-- ===========================================================================

CREATE INDEX communes_geom_idx ON communes USING GIST (geom);
CREATE INDEX hospitals_geom_idx ON hospitals USING GIST (geom);
CREATE INDEX stops_geom_idx ON stops USING GIST (geom);
CREATE INDEX routes_geom_idx ON routes USING GIST (geom);
CREATE INDEX zones_geom_idx ON zones USING GIST (geom);

CREATE INDEX stops_pagerank_idx ON stops (pagerank DESC);
CREATE INDEX stops_criticality_idx ON stops (criticality DESC);
CREATE INDEX stops_commune_idx ON stops (commune);
CREATE INDEX zones_score_idx ON zones (disconnection_score DESC);
CREATE INDEX zones_commune_idx ON zones (commune);
CREATE INDEX communes_disconnection_idx ON communes (disconnection DESC);

CREATE INDEX route_stops_stop_idx ON route_stops (stop_id);
CREATE INDEX route_stops_route_idx ON route_stops (route_id);
CREATE INDEX stop_edges_from_idx ON stop_edges (from_stop);
CREATE INDEX stop_edges_to_idx ON stop_edges (to_stop);
