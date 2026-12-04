// ===========================================================================
// Restricciones e índices · Santiago en Red
// ===========================================================================

CREATE CONSTRAINT stop_id IF NOT EXISTS
FOR (s:Stop) REQUIRE s.stop_id IS UNIQUE;

CREATE CONSTRAINT route_id IF NOT EXISTS
FOR (r:Route) REQUIRE r.route_id IS UNIQUE;

CREATE CONSTRAINT commune_name IF NOT EXISTS
FOR (c:Commune) REQUIRE c.name IS UNIQUE;

CREATE CONSTRAINT zone_id IF NOT EXISTS
FOR (z:Zone) REQUIRE z.cell_id IS UNIQUE;

CREATE CONSTRAINT hospital_name IF NOT EXISTS
FOR (h:Hospital) REQUIRE h.name IS UNIQUE;

CREATE INDEX stop_pagerank IF NOT EXISTS
FOR (s:Stop) ON (s.pagerank);

CREATE INDEX stop_criticality IF NOT EXISTS
FOR (s:Stop) ON (s.criticality);

CREATE INDEX zone_score IF NOT EXISTS
FOR (z:Zone) ON (z.score);
