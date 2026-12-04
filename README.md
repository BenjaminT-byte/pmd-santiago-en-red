# Santiago en Red

**Cobertura y conectividad de la Red Metropolitana de Movilidad**  
Proyecto semestral de Procesamiento Masivo de Datos · Diego Peña y Benjamín Tello

---

## ¿Qué es?

`Santiago en Red` es un pipeline reproducible que cruza el **GTFS estático del DTPM** con
capas geoespaciales (comunas y hospitales) para responder preguntas de cobertura,
centralidad y equidad territorial en Santiago.

El resultado es un **dashboard interactivo en español** (Leaflet + FastAPI) que muestra:

- Las **zonas de 500 m más desconectadas** de paraderos, rutas y hospitales.
- Los **paraderos críticos** por centralidad de grafo y distancia a hospitales.
- Las **comunas** con mayor brecha de cobertura y densidad de oferta.
- Las **comunidades de rutas** que comparten paraderos (Louvain).
- La **comparación entre el feed vigente y el histórico**: paraderos eliminados,
  nuevos y paraderos que perdieron rutas directas.

El proyecto implementa las dos familias del curso:

| Familia | Motor | Uso |
|---|---|---|
| Geoespacial | **PostGIS** | Puntos, líneas, polígonos, proximidad y densidad |
| Grafos | **Neo4j** | Paraderos, rutas, transbordos, centralidad y comunidades |

![Dashboard de Santiago en Red](docs/dashboard.jpeg)

El dashboard y el pipeline funcionan **sin Docker**. También puedes ejecutar todo
el proyecto (dashboard, API, PostGIS y Neo4j) con **Docker Compose**; PostGIS y
Neo4j permiten inspeccionar los mismos resultados con SQL y Cypher.

---

## Demo rápida

### Con Docker (sin instalar Python)

```powershell
docker compose up -d --build
```

Abrir <http://localhost:8000>. La primera vez el contenedor descarga los datos y
genera los artefactos automáticamente. Ver
[reproducir con Docker](#reproducir-con-docker-recomendado).

### Sin Docker (Windows PowerShell)

```powershell
# 1. Crear entorno e instalar dependencias (Windows PowerShell)
.\scripts\setup.ps1

# 2. Descargar datos y ejecutar el pipeline
.\scripts\run_pipeline.ps1

# 3. Levantar el dashboard
.\scripts\serve.ps1
```

Abrir <http://localhost:8000>.

### Sin Docker (macOS/Linux)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m pmd download
python -m pmd build
python -m pmd serve
```

> La primera ejecución descarga ~200 MB de datos GTFS y capas de referencia.
> El pipeline completo tarda entre 20 y 40 segundos con caché.

---

## Resultados destacados (feed 2026-11-14)

| Indicador | Valor |
|---|---:|
| Paraderos con coordenadas | **12.497** |
| Rutas activas | **425** |
| Viajes en miércoles representativo | **10.609** |
| Registros `stop_times` activos | **460.194** |
| Celdas de 500 m analizadas | **6.213** |
| Cobertura a 400 m | **43,3 %** |
| Cobertura a 800 m | **55,2 %** |
| Cobertura a 1.500 m | **68,8 %** |
| Celdas con índice ≥ 60 | **3.893** |
| Paraderos que perdieron rutas directas | **234** |

Las zonas con mayor índice se concentran en comunas rurales o de borde urbano:
**Paine, Lo Barnechea, Colina, San José de Maipo, Peñaflor, Calera de Tango y Buin**.
En el otro extremo, las comunas centrales combinan alta densidad de paraderos con
mayor diversidad de rutas.

---

## Arquitectura

```text
GTFS DTPM ─┐
Comunas ───┼─► ETL (pandas/GeoPandas) ─► Análisis geoespacial (UTM 19S)
Hospitales ┘                              │
                                          ├─► Grafo paradero→paradero (NetworkX)
                                          │     PageRank · betweenness · Louvain
                                          │
                                          ├─► Índice de desconexión por celda de 500 m
                                          │
                                          ├─► Comparación feed vigente vs. histórico
                                          │
                                          ├─► web/data/*.json + *.geojson ─► Dashboard Leaflet
                                          │
                                          └─► Cargas opcionales:
                                                PostGIS  (sql/*.sql)
                                                Neo4j    (cypher/*.cypher)
```

### Flujo del pipeline

1. **Carga GTFS** (`src/pmd/gtfs.py`): filtra paraderos válidos, servicios activos
   del miércoles de referencia y enriquece `stop_times`.
2. **Grafo** (`src/pmd/graph.py`): aristas `NEXT` entre paraderos consecutivos,
   PageRank ponderado por viajes, betweenness aproximado y comunidades Louvain.
3. **Geoespacial** (`src/pmd/geo.py`): asigna comunas, calcula distancia a hospitales,
   construye la grilla de 500 m y el índice de desconexión.
4. **Comparación** (`src/pmd/compare.py`): detecta paraderos/rutas eliminados, nuevos
   y paraderos que perdieron rutas directas.
5. **Exportación** (`src/pmd/export.py`): escribe GeoJSON/JSON para el dashboard y
   parquet reutilizables para PostGIS/Neo4j.
6. **Publicación** (`src/pmd/api.py`): FastAPI sirve el dashboard y una API JSON.

---

## Requisitos

- **Python 3.11+** (probado con 3.13).
- ~500 MB de disco para datos crudos, caché y salidas.
- **Docker Desktop** si se quiere ejecutar todo el stack con Docker o probar
  PostGIS/Neo4j. El dashboard también funciona sin Docker.
- Conexión a internet la primera vez (descarga de GTFS y capas de referencia).

Dependencias principales: `pandas`, `geopandas`, `shapely`, `pyproj`, `scipy`,
`networkx`, `fastapi`, `uvicorn`, `psycopg`, `neo4j`.

---

## Instalación

### Windows (recomendado)

```powershell
.\scripts\setup.ps1
```

El script crea `.venv`, instala `requirements.txt`, instala el paquete en modo
editable y copia `.env.example` a `.env` si no existe.

### Manual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
Copy-Item .env.example .env
```

Si PowerShell bloquea la activación:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

---

## Uso

Todos los comandos se ejecutan con el entorno activo:

```powershell
python -m pmd info        # rutas y comandos disponibles
python -m pmd download    # descarga GTFS, comunas y hospitales
python -m pmd validate    # valida el feed y muestra estadísticas
python -m pmd build       # pipeline completo → web/data/
python -m pmd serve       # dashboard en http://localhost:8000
```

### Opciones útiles de `build`

```powershell
python -m pmd build --no-cache                 # ignora caché parquet
python -m pmd build --no-betweenness           # omite betweenness (más rápido)
python -m pmd build --betweenness-samples 200  # más precisión
python -m pmd build --grid-size 250            # grilla más fina
python -m pmd build --min-shared-routes 3      # comunidades de rutas más estrictas
```

### Dashboard

| Pestaña | Contenido |
|---|---|
| **Resumen** | KPIs, top zonas, paraderos críticos e histograma del índice |
| **Zonas** | Ranking filtrable por score, distancia, rutas o hospitales |
| **Paraderos** | Búsqueda, orden por criticidad/PageRank/hospital/rutas/viajes |
| **Comunas** | Densidad, rutas y brecha de cobertura por comuna |
| **Rutas** | Comunidades Louvain y recorridos destacables |
| **Comparación** | Paraderos eliminados, nuevos y pérdida de rutas directas |
| **Método** | Datos, familias, fórmula y limitaciones |

El mapa parte mostrando sólo celdas **sin cobertura a 400 m** para evitar saturación.
La capa de paraderos se activa al entrar en la pestaña **Paraderos** o al seleccionar
un paradero. El fondo oscuro usa teselas OSM con filtro CSS, sin API key.

### Presentación

La presentación del proyecto está en
[`docs/presentacion_santiago_en_red.pptx`](docs/presentacion_santiago_en_red.pptx)
(21 diapositivas, 16:9, con notas del expositor). Incluye contexto, metodología,
resultados, PostGIS/Neo4j, reproducibilidad y conclusiones.

Para regenerarla:

```powershell
pip install -e ".[dev]"
python scripts/build_presentacion.py
```

---

## API

Con `python -m pmd serve`:

| Endpoint | Descripción |
|---|---|
| `GET /api/health` | Estado de los artefactos |
| `GET /api/summary` | Resumen completo (KPIs, top zonas, comunas, histograma) |
| `GET /api/stops?q=plaza&limit=20` | Búsqueda de paraderos |
| `GET /api/stops/{stop_id}` | Detalle de un paradero |
| `GET /api/zones/top?limit=50&min_score=60` | Zonas ordenadas por índice |
| `GET /api/zones/{cell_id}` | Detalle de una celda |
| `GET /api/communes` | GeoJSON de comunas con métricas |
| `GET /api/feed-diff` | Comparación entre feeds |

Documentación interactiva: <http://localhost:8000/docs>.

---

## Reproducir con Docker (recomendado)

Todo el proyecto —pipeline, dashboard, API, PostGIS y Neo4j— corre con Docker
Compose. No necesitas instalar Python ni dependencias en el host.

### Requisitos

- **Docker Desktop** con Docker Compose v2 (probado con Docker 29 y Compose v5).
- **Git** para clonar el repositorio.
- ~1,5 GB de disco y conexión a internet la primera vez.

### 1. Clonar el repositorio

```powershell
git clone https://github.com/BenjaminT-byte/pmd-santiago-en-red.git
cd pmd-santiago-en-red
```

### 2. (Opcional) ajustar puertos

Copia el archivo de ejemplo sólo si necesitas cambiar los puertos por defecto
(8000, 5432, 7474 y 7687):

```powershell
Copy-Item .env.example .env
```

Edita `.env` si algún puerto está ocupado:

```text
PMD_PORT=8000
PMD_POSTGIS_PORT=5432
PMD_NEO4J_HTTP_PORT=7474
PMD_NEO4J_BOLT_PORT=7687
```

### 3. Construir y levantar el stack

```powershell
docker compose up -d --build
```

Esto construye la imagen `santiago-en-red:latest` y levanta:

| Servicio | Rol | Puerto host |
|---|---|---|
| `app` | Dashboard + API FastAPI | 8000 |
| `postgis` | PostgreSQL 16 + PostGIS 3.4 | 5432 |
| `neo4j` | Neo4j 5.26 Community | 7474 / 7687 |

### 4. Verificar que quedó arriba

```powershell
docker compose ps
docker compose logs -f app
```

Debes ver `pmd-app ... (healthy)`. Luego abre:

- Dashboard: <http://localhost:8000>
- API docs: <http://localhost:8000/docs>
- Healthcheck: <http://localhost:8000/api/health>
- Neo4j Browser: <http://localhost:7474> (`neo4j` / `pmdpassword`)

### 5. Primera ejecución: datos y artefactos

Si `web/data/summary.json` no existe, el contenedor `app` ejecuta
automáticamente:

```text
python -m pmd download   # ~200 MB de GTFS y capas de referencia
python -m pmd build      # grilla, grafo, índice y exportaciones
```

Esto puede tardar unos minutos la primera vez. Los datos quedan en `./data` y
los artefactos en `./web/data` (volúmenes montados en el host), por lo que los
siguientes arranques son inmediatos. Para seguir el progreso:

```powershell
docker compose logs -f app
```

### 6. Reconstruir artefactos o recargar las bases

```powershell
# Volver a ejecutar el pipeline (descarga sólo si falta)
docker compose --profile tools run --rm pipeline

# Cargar resultados en PostGIS y Neo4j
docker compose --profile tools run --rm loader
```

El loader crea el esquema y carga paraderos, rutas, zonas, comunas, hospitales,
aristas y transbordos. Al final imprime consultas de ejemplo.

### 7. Comprobar las cargas

```powershell
# PostGIS
docker exec pmd-postgis psql -U pmd -d pmd -c "SELECT count(*) AS paraderos FROM stops;"

# Neo4j
docker exec pmd-neo4j cypher-shell -u neo4j -p pmdpassword "MATCH (s:Stop) RETURN count(s) AS paraderos;"
```

### 8. Detener el stack

```powershell
# Detener contenedores (conserva datos y artefactos)
docker compose down

# Detener y borrar también los volúmenes de PostGIS/Neo4j
docker compose down -v
```

> `docker compose down -v` **no** borra `./data` ni `./web/data`. Para forzar una
> descarga y build desde cero, elimina esas carpetas y vuelve a levantar el stack.

### Atajos con PowerShell

```powershell
.\scripts\docker.ps1 -Action up        # construir y levantar
.\scripts\docker.ps1 -Action logs      # seguir logs del dashboard
.\scripts\docker.ps1 -Action pipeline  # reconstruir artefactos
.\scripts\docker.ps1 -Action loader    # cargar PostGIS + Neo4j
.\scripts\docker.ps1 -Action down      # detener
```

### Variables de entorno

Se pueden ajustar en `.env` (ver `.env.example`):

```text
PMD_PORT=8000                 # puerto del dashboard en el host
PMD_POSTGIS_PORT=5432         # puerto de PostGIS en el host
PMD_NEO4J_HTTP_PORT=7474      # Neo4j Browser
PMD_NEO4J_BOLT_PORT=7687      # Neo4j Bolt
PMD_AUTO_BUILD=1              # genera artefactos si faltan al arrancar
PMD_BETWEENNESS_SAMPLES=120   # muestras para betweenness aproximado
```

Si un puerto está ocupado, cambia el valor correspondiente en `.env` y vuelve a
ejecutar `docker compose up -d`.

Credenciales por defecto:

```text
PostgreSQL/PostGIS: postgresql://pmd:pmd@localhost:5432/pmd
Neo4j:              bolt://localhost:7687 · neo4j / pmdpassword
Neo4j Browser:      http://localhost:7474
```

Archivos de análisis:

- `sql/01_schema.sql`, `sql/02_indexes.sql`, `sql/03_analysis.sql`
- `cypher/01_constraints.cypher`, `cypher/02_analysis.cypher`

### Ejecutar sólo las bases y usar el entorno local

Si prefieres usar Python en el host y sólo las bases en Docker:

```powershell
docker compose up -d postgis neo4j
python -m pmd postgis
python -m pmd neo4j
```

Si Docker no está corriendo, los comandos de carga fallan con un mensaje claro y
el dashboard sigue funcionando con los artefactos locales.

---

## Estructura del repositorio

```text
Proyecto PMD/
├── src/pmd/
│   ├── config.py        Parámetros, rutas y pesos del índice
│   ├── download.py      Descarga GTFS, comunas y hospitales
│   ├── gtfs.py          Lectura, filtrado y caché del feed
│   ├── graph.py         Grafo, centralidades y comunidades
│   ├── geo.py           Grilla, índice, comunas y hospitales
│   ├── compare.py       Comparación entre feeds
│   ├── export.py        GeoJSON/JSON y parquet
│   ├── pipeline.py      Orquestador del pipeline
│   ├── postgis.py       Carga opcional a PostGIS
│   ├── neo4j_load.py    Carga opcional a Neo4j
│   ├── api.py           FastAPI + estáticos
│   └── cli.py           Comandos `python -m pmd`
├── web/
│   ├── index.html       Dashboard
│   ├── css/style.css    Tema oscuro
│   ├── js/app.js        Lógica Leaflet
│   ├── vendor/leaflet/  Leaflet local (sin CDN)
│   └── data/            Salidas generadas (gitignored)
├── sql/                 Esquema y consultas PostGIS
├── cypher/              Constraints y consultas Neo4j
├── scripts/             Automatización PowerShell, Docker y presentación
├── tests/               Pruebas unitarias
├── docs/
│   ├── metodologia.md   Metodología detallada
│   ├── informe.md       Informe de resultados
│   ├── guia-presentacion.md  Guía para exponer el proyecto
│   └── presentacion_santiago_en_red.pptx  Presentación (21 diapositivas)
├── data/raw/            Insumos descargados (gitignored)
├── Dockerfile           Imagen del pipeline + dashboard
├── .dockerignore
├── docker-compose.yml   Stack completo (app + PostGIS + Neo4j)
├── pyproject.toml
├── requirements.txt
└── .env.example
```

---

## Metodología en una página

- **Feed vigente:** `GTFS_20261114_v2.zip` (14-11-2026).
- **Feed histórico:** `GTFS_20260829.zip` (29-08-2026).
- **Fechas de referencia:** miércoles 18-11-2026 y miércoles 02-09-2026.
- **Grilla:** celdas de 500 m en UTM 19S, restringidas a la Región Metropolitana
  y a ≤4 km de un paradero.
- **Índice de desconexión (0–100):**
  - Acceso a paraderos: **40 %**
  - Densidad de paraderos: **20 %**
  - Diversidad de rutas: **15 %**
  - Frecuencia (viajes/día): **10 %**
  - Centralidad del grafo: **10 %**
  - Distancia a hospitales: **5 %**
- **Grafo:** nodos `Stop`, aristas `NEXT`; PageRank ponderado por viajes,
  betweenness aproximado (120 muestras) y Louvain.
- **Comparación:** diferencias de `stop_id`, rutas por paradero y rutas por feed.

Detalle completo en [`docs/metodologia.md`](docs/metodologia.md), resultados en
[`docs/informe.md`](docs/informe.md), guía para exponer en
[`docs/guia-presentacion.md`](docs/guia-presentacion.md) y presentación en
[`docs/presentacion_santiago_en_red.pptx`](docs/presentacion_santiago_en_red.pptx).

---

## Pruebas

```powershell
pip install -e ".[dev]"
pytest -q
```

Las pruebas usan datos sintéticos y no requieren descargar el GTFS completo.
Cubren utilidades, filtrado de servicios, grafo, grilla geoespacial, comparación
de feeds, exportación y endpoints de la API.

---

## Solución de problemas

| Problema | Solución |
|---|---|
| `Falta ... Ejecuta python -m pmd download` | Ejecutar `python -m pmd download` |
| `Falta summary.json. Ejecuta python -m pmd build` | Ejecutar `python -m pmd build` |
| `UnicodeEncodeError` en Windows | El CLI fuerza UTF-8; usar `python -m pmd ...` actualizado |
| El mapa aparece sin datos | Verificar que `web/data/` tenga los GeoJSON y recargar |
| Las teselas no cargan | Revisar conexión; el dashboard funciona sin fondo |
| Docker no conecta | Abrir Docker Desktop y esperar el daemon; luego `docker compose up -d` |
| `port is already allocated` | Cambiar el puerto en `.env` (`PMD_PORT`, `PMD_POSTGIS_PORT`, etc.) |
| `pmd-app` no llega a `healthy` | `docker compose logs app`; la primera vez tarda por la descarga del GTFS |
| El dashboard abre vacío con Docker | Esperar a que termine el build inicial o correr `docker compose --profile tools run --rm pipeline` |
| `loader` falla al conectar | Esperar a que `postgis` y `neo4j` estén `healthy` (`docker compose ps`) |
| `pip install -e .` advierte por README | Ya resuelto con este archivo |

---

## Fuentes de datos

- **GTFS DTPM:** <https://www.dtpm.cl/index.php/gtfs-vigente>
- **Comunas de Chile:** <https://github.com/fcortes/Chile-GeoJSON>
- **Establecimientos de salud (DEIS-MINSAL):** <https://datos.gob.cl>
- **Hospitales:** establecimientos vigentes con coordenadas y servicio de urgencia.

## Limitaciones

- El GTFS es estático: no hay retrasos ni frecuencias reales.
- La cobertura es euclidiana, no caminabilidad por vereda.
- La comparación entre feeds refleja cambios operacionales, no sólo desvíos.
- Los hospitales no se ponderan por capacidad ni especialidad.
- El índice es una herramienta de priorización, no un juicio normativo.

## Autores

- Diego Peña
- Benjamín Felipe Tello Valdivia

Proyecto semestral · Procesamiento Masivo de Datos · 2026
