# Santiago en Red · Guía para presentar la aplicación

> Documento breve para exponer el proyecto y explicar, sin tecnicismos innecesarios,
> **qué muestra el mapa, qué significa cada color y cómo usar el tablero**.

---

## 1. La idea en una frase

**Santiago en Red** es un tablero interactivo que muestra **qué zonas de la Región
Metropolitana están más desconectadas de la red de transporte público** y **qué
paraderos son más críticos**, combinando la ubicación de los paraderos (datos
geoespaciales) con la importancia de cada uno dentro de la red de viajes (grafo).

En números: analiza **12.497 paraderos**, **425 rutas**, **10.609 viajes diarios**
y **6.213 celdas de 500 m**, además de **45 hospitales** y **52 comunas**.

---

## 2. ¿Cómo se usa? (recorrido de 60 segundos)

1. **Abrir el tablero** en el navegador (por defecto `http://localhost:8000`).
2. En el panel izquierdo elegir una pestaña: **Resumen → Zonas → Paraderos →
   Comunas → Rutas → Comparación → Método**.
3. En el mapa, activar o desactivar capas con el panel **“Capas”** (arriba a la
   derecha): Zonas, Paraderos, Hospitales, Comunas, Rutas y Perdidos.
4. **Pasar el mouse** sobre un elemento para ver un resumen rápido.
5. **Hacer clic** sobre una zona, paradero, comuna, ruta u hospital para abrir el
   panel de detalle con todos sus indicadores.
6. Usar los filtros del panel izquierdo (score mínimo, comuna, búsqueda, orden,
   ruta) para acotar lo que se ve en el mapa.

> Atajo de demostración: pestaña **Zonas** → mover el slider “Score mínimo” a 80
> → el mapa deja solo las celdas más desconectadas. Luego hacer clic en una celda
> roja para mostrar sus componentes.

---

## 3. Las pestañas y qué responde cada una

| Pestaña | Pregunta que responde | Qué muestra |
|---|---|---|
| **Resumen** | ¿Cómo está la red en general? | Indicadores clave, top de zonas y paraderos críticos, histograma del índice |
| **Zonas** | ¿Dónde está la peor cobertura? | Grilla de 500 m coloreada por desconexión, con filtros y ranking |
| **Paraderos** | ¿Qué paraderos importan más? | Buscador y ranking por criticidad, centralidad, rutas o viajes |
| **Comunas** | ¿Cómo se compara cada comuna? | Tabla de densidad, rutas y brecha de cobertura |
| **Rutas** | ¿Qué recorridos son redundantes? | Comunidades de rutas y selector para destacar un recorrido |
| **Comparación** | ¿Qué cambió entre feeds? | Paraderos eliminados/nuevos, rutas perdidas y capa de paraderos perdidos |
| **Método** | ¿Cómo se calculó todo? | Datos, familias, fórmula del índice y limitaciones |

---

## 4. El mapa: capas y leyendas

El mapa superpone varias capas. La leyenda (abajo a la derecha) cambia según lo
que se esté visualizando.

### 4.1 Zonas (grilla de 500 m) — la capa principal

Cada **celda de 500 × 500 m** recibe un **índice de desconexión de 0 a 100**.
Mientras más alto, más desconectada está la zona.

| Color | Rango | Significado |
|---|---|---|
| 🟢 Verde `#10b981` | 0 – 20 | **Muy conectada**: cerca de paraderos y con buena oferta |
| 🟩 Lima `#84cc16` | 20 – 40 | **Conectada** |
| 🟡 Ámbar `#f59e0b` | 40 – 60 | **Media** |
| 🟠 Naranja `#f97316` | 60 – 80 | **Desconectada** |
| 🔴 Rojo `#ef4444` | 80 – 100 | **Muy desconectada**: lejos de paraderos y con poca oferta |

La **opacidad** también aumenta con el score: las celdas rojas se ven más sólidas.

**El índice combina seis componentes** (cada una normalizada de 0 a 1):

| Componente | Peso | Qué mide |
|---|---:|---|
| Acceso a paraderos | 40 % | Distancia al paradero más cercano (hasta 1.500 m) |
| Densidad | 20 % | Cantidad de paraderos en la celda |
| Diversidad de rutas | 15 % | Rutas distintas que pasan por la celda |
| Frecuencia | 10 % | Viajes por día en la celda |
| Centralidad | 10 % | Importancia de los paraderos en el grafo (PageRank) |
| Acceso a hospitales | 5 % | Distancia al hospital más cercano (hasta 5.000 m) |

> Regla de lectura: **verde = no es prioridad; rojo = candidato a intervención.**

**Clases de acceso** que aparecen en los detalles:

| Clase | Distancia al paradero |
|---|---|
| Cubierta | ≤ 400 m (5 min a pie) |
| Cobertura media | 400 – 800 m (10 min) |
| Baja cobertura | 800 – 1.500 m (15 min) |
| Sin cobertura | > 1.500 m |

En la pestaña **Zonas** se puede cambiar el color de la grilla con **“Colorear por”**:

| Opción | Verde | → | Rojo |
|---|---|---|---|
| Índice de desconexión | 0 | → | 100 |
| Distancia al paradero | 0 m | → | 1.500+ m |
| Diversidad de rutas (inversa) | 10+ rutas | → | 0 rutas |
| Distancia a hospitales | 0 m | → | 5.000+ m |

### 4.2 Paraderos (puntos)

Cada punto es un paradero. **El tamaño crece con la cantidad de rutas** y **el
color indica su criticidad**.

| Color | Significado |
|---|---|
| 🔴 Rojo `#ef4444` | Criticidad **≥ 80**: muy importante y lejos de un hospital |
| 🟠 Naranja `#f97316` | Criticidad **60 – 80** |
| 🟡 Amarillo `#f59e0b` | Criticidad **40 – 60** |
| 🟣 Violeta `#a78bfa` | Criticidad baja, pero **≥ 8 rutas** (nodo muy conectado) |
| 🔵 Cian `#22d3ee` | Resto: criticidad baja y menos de 8 rutas |

> **Criticidad** = 60 % centralidad en el grafo (PageRank) + 40 % lejanía al
> hospital más cercano. Valores altos = paraderos relevantes para la red que
> además están lejos de servicios de salud.

### 4.3 Rutas (líneas)

Cada línea es el recorrido de una ruta, dibujado con **su color oficial del
GTFS**. Al elegir una ruta en el selector, se resalta y las demás se atenúan.
Las **comunidades** agrupan rutas que comparten muchos paraderos.

### 4.4 Hospitales (cruz ✚)

Marcador rosa con una cruz. Al hacer clic muestra comuna, urgencia, complejidad y
la distancia al paradero más cercano. Sirven como referencia para el componente
de acceso a salud.

### 4.5 Comunas (borde gris punteado)

Delimitan la Región Metropolitana. Al hacer clic se abre el detalle de la comuna
y se puede **filtrar la grilla** solo a esa comuna.

### 4.6 Paraderos perdidos (puntos rosados)

Aparecen en la pestaña **Comparación**. Son paraderos del feed anterior que ya no
existen en el feed vigente. Se dibujan como puntos pequeños rosados `#fb7185`.

---

## 5. Cómo interpretar los datos

### 5.1 Indicadores del Resumen

| Indicador | Qué significa |
|---|---|
| **Paraderos** | Puntos con coordenadas del feed vigente |
| **Rutas** | Recorridos activos |
| **Viajes/día** | Servicios programados para un miércoles representativo |
| **Cobertura 400 m** | % del área analizada a ≤ 400 m de un paradero |

Valores actuales: **43,3 %** a 400 m, **55,2 %** a 800 m y **68,8 %** a 1.500 m.
Es decir, más de la mitad del área analizada queda a más de 400 m de un paradero.

### 5.2 Histograma del índice

Muestra cuántas celdas hay en cada rango. La distribución es **bimodal**: hay un
grupo de zonas bien conectadas (cercanas al centro) y una masa grande de celdas
muy desconectadas (borde urbano y comunas rurales).

### 5.3 Tabla de comunas

- **Densidad**: paraderos por km².
- **Celdas sin 400 m**: % de las celdas analizadas de la comuna que quedan a más
  de 400 m de un paradero.
- **Desconexión**: promedio del índice en las celdas de la comuna.
- Las comunas sin celdas analizadas se muestran como **“sin datos”** y no reciben
  un índice (no es que estén perfectamente conectadas).

### 5.4 Comunidades de rutas

Un grupo de recorridos que comparten paraderos entre sí. Sirve para ver
**redundancia**: si muchas rutas usan el mismo corredor, hay buena frecuencia
pero también vulnerabilidad si ese corredor se interrumpe.

### 5.5 Comparación de feeds

- **Paraderos eliminados**: ya no están en el feed vigente.
- **Paraderos nuevos**: aparecen solo en el feed vigente.
- **Perdieron rutas**: siguen existiendo, pero con menos recorridos directos.
- **Rutas eliminadas / nuevas / modificadas**.

> Advertencia para la presentación: la comparación usa los feeds **14-11-2026**
> y **29-08-2026**. Reproduce la metodología de la propuesta, pero **no es el
> evento exacto de los desvíos de diciembre de 2025**.

---

## 6. Cómo está hecha la aplicación (lo esencial)

```
GTFS DTPM  ─┐
Comunas    ─┼─►  Pipeline Python  ─►  GeoJSON/JSON  ─►  Dashboard Leaflet
Hospitales ─┘     (pandas, GeoPandas,      estáticos        (mapa interactivo)
                   Shapely, NetworkX)              │
                                                   └─►  API FastAPI
                                                   └─►  PostGIS (opcional)
                                                   └─►  Neo4j (opcional)
```

| Pieza | Rol |
|---|---|
| **GTFS** | Paraderos, rutas, viajes, horarios y recorridos |
| **Python + GeoPandas/Shapely** | Limpieza, grilla de 500 m y cálculo de distancias en UTM 19S |
| **NetworkX** | Grafo de paraderos, PageRank, betweenness y comunidades (Louvain) |
| **PostGIS** | Familia geoespacial: puntos, líneas y polígonos; consultas de proximidad |
| **Neo4j** | Familia de grafos: `Stop`, `Route`, `NEXT`, `STOPS_AT`, `TRANSFER` |
| **FastAPI** | Sirve el dashboard y una API REST con los resultados |
| **Leaflet + OpenStreetMap** | Mapa interactivo, sin necesidad de API key |

**Lo importante:** el dashboard funciona **sin Docker**. PostGIS y Neo4j son
cargas opcionales para inspeccionar los mismos resultados con SQL y Cypher.

### Estructura del grafo

- Nodos: **paraderos** y **rutas**.
- `NEXT`: paradero → paradero dentro de un mismo viaje.
- `STOPS_AT`: ruta → paradero.
- `TRANSFER`: paraderos a ≤ 300 m entre sí.
- Comunidades: Louvain sobre el grafo de paraderos y sobre la proyección
  ruta → ruta (arista si comparten ≥ 2 paraderos).

---

## 7. Cómo ejecutarla

```powershell
# 1) Preparar entorno (una vez)
.\scripts\setup.ps1

# 2) Descargar datos y ejecutar el pipeline
.\scripts\run_pipeline.ps1

# 3) Levantar el dashboard
.\scripts\serve.ps1
```

Equivalentes directos:

```powershell
python -m pmd download
python -m pmd build
python -m pmd serve
```

También puedes ejecutar **todo el proyecto con Docker** (dashboard + API +
PostGIS + Neo4j) sin instalar Python en el host:

```powershell
docker compose up -d --build
```

El dashboard queda en <http://localhost:8000>. La primera vez, el contenedor
descarga los datos y genera los artefactos automáticamente.

Para cargar los resultados en PostGIS y Neo4j:

```powershell
docker compose --profile tools run --rm loader
```

Documentación completa: [`README.md`](../README.md),
[`docs/metodologia.md`](metodologia.md) y [`docs/informe.md`](informe.md).

---

## 8. Limitaciones que conviene mencionar

1. El GTFS es **estático**: no hay retrasos, cancelaciones ni frecuencias reales.
2. La cobertura es **geométrica** (distancia en línea recta), no caminabilidad
   por vereda, pendiente o accesibilidad universal.
3. La grilla de 500 m puede mezclar usos de suelo distintos dentro de una celda.
4. El análisis se restringe a **≤ 4 km de un paradero**; 9 comunas rurales quedan
   sin celdas analizadas.
5. El índice es una **herramienta de priorización**, no una medida normativa de
   equidad.
6. La comparación de feeds puede reflejar ajustes operacionales, no solo desvíos.

---

## 9. Guion corto para la presentación (2–3 minutos)

> “Santiago en Red responde una pregunta concreta: **¿qué zonas de Santiago están
> más desconectadas del transporte público y qué paraderos son más críticos?**
>
> Partimos del GTFS del DTPM, lo cruzamos con comunas y hospitales, y construimos
> dos vistas: una **geoespacial**, con una grilla de 500 metros, y una de **grafo**,
> con paraderos y rutas.
>
> En el mapa, cada celda se pinta de **verde a rojo** según su índice de
> desconexión: verde significa bien conectada y rojo, muy desconectada. Los
> paraderos se pintan según su **criticidad**: rojo si son muy importantes para la
> red y están lejos de un hospital. Los hospitales son las cruces rosadas.
>
> El resultado principal: la cobertura a 400 metros llega solo al **43 %** del
> área analizada, y la desconexión se concentra en el **borde urbano** —Paine, Lo
> Barnechea, Colina y comunas rurales—. En el centro, en cambio, la red es densa
> pero con alta redundancia de corredores.
>
> El tablero permite filtrar por score, comuna o ruta, y hacer clic en cualquier
> elemento para ver sus indicadores. Todo es reproducible con un pipeline en
> Python y funciona sin Docker; PostGIS y Neo4j quedan como apoyo para consultas
> espaciales y de grafo.”
