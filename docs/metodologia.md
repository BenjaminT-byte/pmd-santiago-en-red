# Metodología · Santiago en Red

Documento técnico del pipeline. Complementa el [`README.md`](../README.md) y el
[`informe.md`](informe.md).

---

## 1. Datos de entrada

### 1.1 GTFS del DTPM

| Feed | Archivo | Publicación | Fecha de referencia | Uso |
|---|---|---|---|---|
| Vigente | `GTFS_20261114_v2.zip` | 14-11-2026 | miércoles 18-11-2026 | Análisis principal |
| Histórico | `GTFS_20260829.zip` | 29-08-2026 | miércoles 02-09-2026 | Comparación |

Se usan las tablas `stops.txt`, `routes.txt`, `trips.txt`, `stop_times.txt`,
`shapes.txt`, `calendar.txt` y `calendar_dates.txt`.

**Filtros aplicados:**

1. **Paraderos:** sólo `location_type` vacío o `0` (puntos de embarque). Se excluyen
   estaciones (`1`), entradas (`2`), nodos (`3`) y áreas (`4`). También se exigen
   coordenadas numéricas dentro de rango.
2. **Servicios activos:** se evalúa `calendar.txt` para el día de referencia y se
   aplican excepciones de `calendar_dates.txt` (`exception_type=1` agrega,
   `exception_type=2` elimina).
3. **Viajes:** sólo viajes cuyo `service_id` está activo.
4. **`stop_times`:** sólo registros de viajes activos, ordenados por
   `trip_id` y `stop_sequence`.

**Conteos del feed vigente:**

| Elemento | Filas crudas | Tras filtrado |
|---|---:|---:|
| `stops.txt` | 18.486 | **12.497** paraderos |
| `routes.txt` | 425 | **425** rutas |
| `trips.txt` | 26.137 | **10.609** viajes activos |
| `stop_times.txt` | 1.098.717 | **460.194** registros activos |
| `shapes.txt` | 456.784 | 456.784 puntos |

> **Diferencia con la propuesta.** La propuesta cita 13.054 paraderos, 20.293 viajes
> y 1.168.426 `stop_times`. Esos valores corresponden a otra versión del feed y a
> conteos sin filtrar por tipo de paradero ni por día operativo. El feed actual
> contiene 18.486 filas en `stops.txt`, de las cuales 12.497 son puntos de embarque
> (`location_type=0`); los 26.137 viajes incluyen todos los servicios de la semana,
> y sólo 10.609 operan el miércoles de referencia. El pipeline documenta y conserva
> ambos conteos en `run_metadata.json`.

### 1.2 Comunas

GeoJSON de Chile (`fcortes/Chile-GeoJSON`), filtrado a la Región Metropolitana.
Se normaliza el nombre, se corrige la geometría con `make_valid()` y se eliminan
duplicados. Resultado: **52 comunas**.

### 1.3 Hospitales

CSV de establecimientos DEIS-MINSAL. Se filtran:

- `RegionGlosa` contiene “Metropolitana”.
- `TipoEstablecimientoGlosa` contiene “Hospital”.
- `EstadoFuncionamiento` contiene “Vigente”.
- Coordenadas numéricas presentes.

Resultado: **45 hospitales vigentes** con latitud, longitud, urgencia y complejidad.

---

## 2. Preparación geoespacial

### 2.1 Sistemas de referencia

- **WGS84 (EPSG:4326):** almacenamiento y exportación GeoJSON.
- **UTM 19S (EPSG:32719):** todos los cálculos de distancia, área y grilla.

Las distancias euclidianas en UTM 19S son métricas y adecuadas para la escala
metropolitana. No se usa `geography` para el cálculo principal porque la grilla
es regular en metros; PostGIS valida las mismas relaciones con `ST_Distance`.

### 2.2 Asignación de comunas

1. `spatial join` punto-dentro-de-polígono (`predicate="within"`).
2. Para paraderos fuera de todo polígono, `sjoin_nearest` en UTM 19S asigna la
   comuna más cercana.
3. Si aun así no hay coincidencia, se usa `"Sin comuna"`.

### 2.3 Acceso a hospitales

Para cada paradero se calcula la distancia al hospital más cercano con un
`cKDTree` en UTM 19S. Se guarda distancia y nombre del hospital.

### 2.4 Criticidad de paraderos

La criticidad combina centralidad y acceso a salud:

```text
criticality = 100 × (0,60 × percentile_rank(PageRank)
                   + 0,40 × percentile_rank(distancia_hospital))
```

El rango percentil es robusto ante empates y distribuciones asimétricas.
Un valor alto indica un paradero central en la red y alejado de un hospital.

---

## 3. Grilla de desconexión

### 3.1 Construcción

- Celdas cuadradas de **500 m** (configurable con `--grid-size`).
- La grilla cubre el bounding box de los paraderos y se recorta a:
  - centroides dentro de la Región Metropolitana, y
  - celdas a **≤4 km** de algún paradero.
- Identificador estable `C{ix}_{iy}` a partir de la esquina inferior izquierda.
- Cada celda hereda la comuna de su centroide.

Resultado del feed vigente: **6.213 celdas**.

### 3.2 Variables por celda

| Variable | Cálculo |
|---|---|
| `nearest_stop_m` | 0 si hay paradero en la celda; si no, distancia del centroide al paradero más cercano |
| `stop_count` | paraderos dentro de la celda |
| `route_count` | rutas distintas que pasan por esos paraderos |
| `trips` | suma de viajes/día de los paraderos de la celda |
| `avg_centrality` | PageRank promedio de los paraderos de la celda |
| `nearest_hospital_m` | distancia del centroide al hospital más cercano |
| `dist_center_km` | distancia al centro de Santiago (Plaza de Armas) |

### 3.3 Componentes normalizadas

Cada componente va de 0 (buena cobertura) a 1 (máxima desconexión):

```text
s_access     = clip(nearest_stop_m / 1500, 0, 1)
s_density    = 1 − clip(stop_count / 8, 0, 1)
s_diversity  = 1 − clip(route_count / 10, 0, 1)
s_frequency  = 1 − clip(trips / 500, 0, 1)
s_centrality = 1 − clip(avg_centrality / p95(avg_centrality), 0, 1)
s_hospital   = clip(nearest_hospital_m / 5000, 0, 1)
```

### 3.4 Índice final

```text
score = 100 × (
    0,40 × s_access
  + 0,20 × s_density
  + 0,15 × s_diversity
  + 0,10 × s_frequency
  + 0,10 × s_centrality
  + 0,05 × s_hospital
)
```

**Interpretación:**

| Rango | Etiqueta |
|---|---|
| 0–20 | Muy conectada |
| 20–40 | Conectada |
| 40–60 | Media |
| 60–80 | Desconectada |
| 80–100 | Muy desconectada |

### 3.5 Cobertura peatonal

Se usan tres umbrales estándar de caminata:

- **400 m** ≈ 5 minutos.
- **800 m** ≈ 10 minutos.
- **1.500 m** ≈ 15 minutos.

Una celda está cubierta si `nearest_stop_m` es menor o igual al umbral.
La cobertura global es la proporción del área analizada que cumple el umbral.

### 3.6 Comunas sin datos

Si una comuna no contiene ninguna celda analizada (porque todos sus centroides
están a más de 4 km de un paradero), **no se le asigna desconexión 0**. Se marca
`has_zones=false` y las métricas de desconexión quedan nulas (`null` en JSON).
Esto evita confundir “sin evidencia” con “buena cobertura”. En el feed vigente,
9 comunas quedan en esta situación.

---

## 4. Grafo de paraderos

### 4.1 Aristas `NEXT`

Para cada viaje, se ordenan sus paradas por `stop_sequence` y se crea una arista
entre paradas consecutivas:

```text
stop_i → stop_{i+1}
```

Se agregan por par origen→destino:

- `trips`: viajes distintos que usan el par.
- `routes`: rutas distintas.
- `travel_time`: mediana de `arrival_{i+1} − departure_i` (segundos, ≥0).

Se excluyen autociclos y pares sin parada siguiente.

### 4.2 Grafo no dirigido

Para centralidades y comunidades se usa una versión no dirigida agregada:

- Extremos ordenados `(min(a,b), max(a,b))`.
- `trips` sumados, `routes` máximo, `travel_time` mediana.

### 4.3 Centralidades

| Métrica | Implementación |
|---|---|
| Grado | `degree` y `degree(weight="trips")` |
| PageRank | `nx.pagerank(directed, weight="trips", alpha=0,85)` |
| Betweenness | `nx.betweenness_centrality(undirected, k=120, normalized=True)` |
| Clustering | `nx.clustering(undirected)` |
| Comunidades | `nx.community.louvain_communities(undirected, weight="trips", seed=42)` |

El betweenness es **aproximado** con 120 nodos fuente para mantener el pipeline
bajo 40 segundos. El número de muestras se guarda en `summary.meta` y puede
aumentarse con `--betweenness-samples`.

### 4.4 Comunidades de rutas

Se proyecta un grafo ruta→ruta:

- Nodos: rutas.
- Arista: dos rutas comparten al menos `min_shared_routes` paraderos (por defecto 2).
- Peso: cantidad de paraderos compartidos.
- Atributo: Jaccard `|A∩B| / |A∪B|`.

Luego se aplica Louvain con peso `shared`. Resultado: **18 comunidades** en el
feed vigente, con una comunidad dominante de 79 rutas y varias comunidades
pequeñas (incluyendo los servicios `MTN`/`MTR`).

---

## 5. Comparación de feeds

### 5.1 Paraderos

- **Eliminados:** `stop_id` presente en el feed histórico y ausente en el vigente.
  Se reporta `trips_prev`, `routes_prev`, rutas perdidas y distancia al paradero
  actual más cercano.
- **Nuevos:** `stop_id` ausente en el histórico y presente en el vigente.
- **Comunes con cambios:** paraderos presentes en ambos que perdieron o ganaron
  rutas directas. Se reporta `routes_before`, `routes_after`, `lost_routes`,
  `gained_routes`, `trips_before`, `trips_after` y `trips_lost`.

### 5.2 Rutas

- **Eliminadas / nuevas:** por `route_id`.
- **Modificadas:** rutas presentes en ambos con paraderos perdidos o ganados.
  Se reporta `stops_before`, `stops_after`, `stops_lost`, `stops_gained` y los
  identificadores de paraderos.

### 5.3 Frecuencia perdida

No se compara frecuencia real (no existe en GTFS estático). Se usa como
aproximación:

```text
trips_lost = max(0, trips_before − trips_after)
```

para paraderos comunes, y `trips_prev` para paraderos eliminados. Es una cota
superior de la frecuencia habitual perdida.

---

## 6. Implementación en PostGIS

El esquema (`sql/01_schema.sql`) define:

| Tabla | Geometría | Contenido |
|---|---|---|
| `communes` | `MULTIPOLYGON` | Métricas agregadas por comuna |
| `hospitals` | `POINT` | Hospitales vigentes |
| `stops` | `POINT` | Paraderos con centralidad y criticidad |
| `routes` | `MULTILINESTRING` | Recorridos representativos |
| `route_stops` | — | Relación ruta–paradero |
| `stop_edges` | — | Aristas del grafo |
| `zones` | `POLYGON` | Celdas de 500 m con índice |

Índices GIST en todas las geometrías y B-tree en score, PageRank y criticidad.
`sql/03_analysis.sql` contiene consultas para:

1. Resumen general.
2. Densidad y diversidad por comuna.
3. Cobertura peatonal por comuna.
4. Zonas más desconectadas.
5. Paraderos críticos.
6. Hospitales con menor oferta de paraderos cercanos.
7. Brecha de cobertura por comuna.

La carga se hace con `COPY FROM STDIN` para evitar `INSERT` fila a fila.

---

## 7. Implementación en Neo4j

El modelo (`cypher/01_constraints.cypher`) usa:

```text
(:Stop {stop_id, name, lat, lon, commune, pagerank, betweenness, ...})
(:Route {route_id, short_name, long_name, color, community})
(:Commune {name, province, ...})
(:Zone {cell_id, score, ...})
(:Hospital {name, ...})

(:Stop)-[:NEXT {trips, routes, travel_time}]->(:Stop)
(:Route)-[:STOPS_AT {stop_sequence, trips}]->(:Stop)
(:Stop)-[:TRANSFER {distance_m}]-(:Stop)
(:Stop)-[:IN_COMMUNE]->(:Commune)
(:Stop)-[:IN_ZONE]->(:Zone)
(:Hospital)-[:NEAREST_TO {distance_m}]->(:Stop)
```

`cypher/02_analysis.cypher` incluye consultas para:

- Paraderos con mayor PageRank.
- Paraderos con mayor betweenness.
- Rutas que comparten más paraderos.
- Comunidades de rutas.
- Paraderos críticos alejados de hospitales.
- Zonas desconectadas por comuna.
- Camino más corto entre dos paraderos.

La carga es por lotes de 5.000 filas con `UNWIND $rows`.

---

## 8. Validación y control de calidad

- **Conteos:** `python -m pmd validate` muestra filas crudas, filtradas y servicios
  activos.
- **GeoJSON:** todos los archivos se escriben con `json.dump` y se validan como
  `FeatureCollection`; no se permiten `NaN` ni `Infinity`.
- **Caché:** los parquet se invalidan si cambia la ruta del feed o la fecha de
  referencia.
- **Consola Windows:** el CLI fuerza UTF-8 para evitar `UnicodeEncodeError`.
- **Sin datos:** las comunas sin celdas se exportan con `null`, no con 0.
- **Pruebas:** `pytest -q` cubre utilidades, GTFS, grafo, grilla, exportación y API.

---

## 9. Limitaciones

1. **GTFS estático:** no hay retrasos, cancelaciones ni frecuencias reales.
2. **Cobertura euclidiana:** no considera veredas, barreras, pendientes ni accesibilidad.
3. **Grilla regular:** una celda de 500 m puede mezclar usos de suelo muy distintos.
4. **Umbral de 4 km:** las comunas rurales extremas quedan fuera del análisis.
5. **Betweenness aproximado:** 120 muestras es un compromiso entre costo y precisión.
6. **Hospitales:** no se pondera por capacidad, especialidad ni urgencias efectivas.
7. **Comparación:** los cambios entre feeds pueden deberse a ajustes operacionales,
   no sólo a desvíos; la frecuencia perdida es una aproximación.
8. **Índice:** es una herramienta de priorización, no una medida normativa de
   equidad ni una evaluación de política pública.

---

## 10. Reproducibilidad

```powershell
python -m pmd download
python -m pmd validate
python -m pmd build
python -m pmd serve
```

Artefactos generados:

```text
web/data/summary.json
web/data/stops.geojson
web/data/zones.geojson
web/data/routes.geojson
web/data/communes.geojson
web/data/hospitals.geojson
web/data/lost_stops.geojson
web/data/added_stops.geojson
web/data/feed_diff.json
web/data/route_communities.json

data/processed/run_metadata.json
data/processed/stops_access.parquet
data/processed/stops_centrality.parquet
data/processed/stop_edges.parquet
data/processed/route_communities.parquet
data/processed/zones.parquet
data/processed/communes.parquet
```

Tiempo típico: **20–40 s** con caché; la descarga inicial depende de la red.
