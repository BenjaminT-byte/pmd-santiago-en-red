"""PMD · Red Metropolitana de Movilidad.

Pipeline de análisis masivo del feed GTFS del DTPM combinando:
  - familia geoespacial (PostGIS / GeoPandas)
  - familia de grafos (Neo4j / NetworkX)

El paquete también genera un dashboard Leaflet autocontenido en ``web/``.
"""

__version__ = "1.0.0"
