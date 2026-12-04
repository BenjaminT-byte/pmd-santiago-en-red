# Informe de resultados · Santiago en Red

**Proyecto:** Cobertura y conectividad de la Red Metropolitana de Movilidad  
**Integrantes:** Diego Peña · Benjamín Felipe Tello Valdivia  
**Curso:** Procesamiento Masivo de Datos · 2026

---

## Resumen ejecutivo

Se construyó un pipeline reproducible que integra el GTFS estático del DTPM con
capas geoespaciales de comunas y hospitales, y con un grafo de paraderos y rutas.
El dashboard resultante permite explorar **6.213 celdas de 500 m**, **12.497
paraderos**, **425 rutas** y **45 hospitales** de la Región Metropolitana.

Los principales hallazgos son:

1. **La cobertura peatonal es baja en el borde urbano.** Sólo el **43,3 %** del
   área analizada queda a ≤400 m de un paradero; un **31,2 %** queda a más de
   1.500 m.
2. **La desconexión se concentra en comunas rurales y de borde.** Paine, Lo
   Barnechea, Colina, San José de Maipo, Peñaflor, Calera de Tango y Buin
   presentan los índices más altos.
3. **La densidad de paraderos no garantiza diversidad de rutas.** La correlación
   entre densidad y número de rutas es moderada (r ≈ 0,46), mientras que el
   número absoluto de paraderos y rutas se correlaciona fuerte (r ≈ 0,78).
4. **La red tiene comunidades de rutas muy marcadas.** La mayor agrupa 79 rutas
   y 3.422 paraderos; varias comunidades pequeñas concentran servicios
   alimentadores o expresos.
5. **234 paraderos perdieron rutas directas** entre agosto y noviembre de 2026.
   La mayoría de los 13 paraderos eliminados tiene un paradero actual a menos de
   250 m, lo que sugiere renumeración o reubicación más que pérdida de cobertura.
6. **Los paraderos más críticos** combinan alta centralidad y lejanía a
   hospitales: Quilicura (Lo Marcoleta) y Puente Alto (Juanita/Acceso Sur) lideran
   el ranking, con 6,6–7,3 km al hospital más cercano.

---

## 1. Contexto y datos

### 1.1 Fuentes

| Fuente | Versión | Uso |
|---|---|---|
| GTFS DTPM | `GTFS_20261114_v2.zip` (14-11-2026) | Feed vigente |
| GTFS DTPM | `GTFS_20260829.zip` (29-08-2026) | Comparación |
| Comunas | GeoJSON de Chile (RM) | 52 comunas |
| Hospitales | DEIS-MINSAL, establecimientos vigentes | 45 hospitales |

### 1.2 Fechas de referencia

- Feed vigente: **miércoles 18-11-2026**.
- Feed histórico: **miércoles 02-09-2026**.

Se elige miércoles para evitar el efecto de fin de semana y usar un día laboral
representativo. Los servicios activos se obtienen de `calendar.txt` y
`calendar_dates.txt`.

### 1.3 Conteos

| Elemento | Vigente | Histórico |
|---|---:|---:|
| Paraderos (`location_type=0`) | 12.497 | 12.456 |
| Rutas | 425 | 427 |
| Viajes activos | 10.609 | 10.621 |
| `stop_times` activos | 460.194 | 459.928 |
| Celdas de 500 m | 6.213 | — |
| Comunas con datos | 43 | — |
| Comunas sin celdas analizadas | 9 | — |

> **Nota sobre la propuesta.** La propuesta original citaba 13.054 paraderos,
> 20.293 viajes y 1.168.426 `stop_times`, y aludía al feed con desvíos de la
> segunda vuelta presidencial de diciembre de 2025. Al ejecutar el proyecto, el
> feed vigente publicado por DTPM es el **14-11-2026**. Por eso el análisis usa
> ese feed y el histórico disponible (29-08-2026). La comparación reproduce la
> metodología de la pregunta, pero **no debe interpretarse como el efecto exacto
> de los desvíos de 2025**. Los conteos también difieren porque el pipeline filtra
> paraderos de embarque y servicios activos del día de referencia.

---

## 2. Panorama de la red

| Indicador | Valor |
|---|---:|
| Paraderos | 12.497 |
| Rutas | 425 |
| Viajes/día | 10.609 |
| `stop_times` | 460.194 |
| Rutas por paradero (promedio) | 3,23 |
| Viajes por paradero (promedio) | 36,8 |
| Cobertura 400 m | 43,3 % |
| Cobertura 800 m | 55,2 % |
| Cobertura 1.500 m | 68,8 % |
| Área analizada | 1.553,2 km² |
| Área sin cobertura 400 m | 880,2 km² |
| Celdas con score ≥ 60 | 3.893 |
| Celdas con score ≥ 80 | 2.831 |
| Score medio | 66,8 |
| Paraderos críticos (criticidad ≥ 80) | 976 |

La distribución del índice es bimodal: hay un grupo de celdas bien conectadas
(281 celdas entre 0 y 10) y una masa importante de celdas muy desconectadas
(2.338 celdas entre 90 y 100). Esto refleja la coexistencia de un centro denso
con una periferia extensa y de baja densidad.

---

## 3. Pregunta 1: paraderos sin recorrido directo y frecuencia perdida

### 3.1 Resultado general

| Indicador | Valor |
|---|---:|
| Paraderos eliminados | **13** |
| Paraderos nuevos | **54** |
| Paraderos comunes que perdieron rutas | **234** |
| Pares paradero–ruta perdidos | **248** |
| Paraderos que ganaron rutas | **55** |
| Rutas eliminadas | **3** |
| Rutas nuevas | **1** |
| Rutas modificadas | **68** |
| Viajes/día perdidos en paraderos eliminados | **180** |

### 3.2 Paraderos eliminados con más frecuencia

| Paradero | Nombre | Viajes previos | Rutas previas | Rutas perdidas | Paradero actual más cercano |
|---|---|---:|---:|---|---:|
| PA665 | Parada 11 / (M) La Moneda | 33 | 3 | 301, 306, 509 | 25,9 m |
| PA718 | Hermanos Amunátegui / Catedral | 24 | 3 | 201, 264N, 271 | 118,4 m |
| PD1201 | Av. Príncipe de Gales / Las Arañas | 24 | 3 | 412, 432N, D18 | 50,4 m |
| PG1683 | El Parque / Los Cipreses | 11 | 1 | F03 | 246,9 m |
| PG1692 | Los Álamos / El Parque | 11 | 1 | F03 | 479,8 m |
| PG559 | El Parque / Los Olmos | 11 | 1 | F03 | 40,3 m |
| PG557 | Los Duraznos / Los Cipreses | 11 | 1 | F03 | 229,2 m |
| PG1693 | Los Álamos / El Parque | 11 | 1 | F03 | 423,3 m |
| PA86 | Parada 9 / (M) La Moneda | 10 | 1 | 509 | 63,1 m |
| PE1550 | Santa Inés / Av. La Florida | 10 | 1 | E20 | 30,6 m |

**Lectura:** la mayoría de los paraderos eliminados tiene un paradero actual a
menos de 250 m. Esto sugiere **renumeración, reubicación o consolidación de
paradas**, más que una pérdida neta de cobertura. Las excepciones (PG1692 y
PG1693, a 423–480 m) sí podrían implicar un aumento real de la caminata para
algunos usuarios.

### 3.3 Paraderos comunes que perdieron más rutas directas

| Paradero | Nombre | Rutas perdidas | Viajes antes → después |
|---|---|---|---:|
| PA212 | Tarapacá / Lord Cochrane | 201, 264N, 301, 306 | 66 → 40 |
| PA299 | Hermanos Amunátegui / General Mackenna | 301, 306, 509 | 68 → 35 |
| PA286 | Club Hípico / Av. Pedro Montt | 119, H07, I01 | 24 → 10 |
| PG1655 | Avenida Santa Rosa / Quellón | 207, 207c | 36 → 19 |
| PA717 | Tarapacá / Zenteno | 201, 264N | 44 → 30 |
| PA218 | Hermanos Amunátegui / Moneda | 201, 264N | 35 → 31 |
| PA219 | Hermanos Amunátegui / Huérfanos | 301, 306 | 33 → 31 |
| PA220 | Hermanos Amunátegui / Santo Domingo | 301, 306 | 33 → 31 |
| PA719 | Hermanos Amunátegui / San Pablo | 201, 264N | 24 → 31 |
| PA720 | Parada 12 / (M) La Moneda | 201, 264N | 35 → 42 |

El corredor **Hermanos Amunátegui / Tarapacá** (centro de Santiago) concentra la
mayor pérdida de rutas directas. Es coherente con ajustes de recorridos que
redistribuyen servicios entre paradas cercanas, más que con una caída de oferta
en la zona.

### 3.4 Rutas eliminadas y nueva

| Tipo | Ruta | Nombre | Paraderos | Viajes/día |
|---|---|---|---:|---:|
| Eliminada | 507c | (M) Parque O'Higgins – Peñalolén | 61 | 12 |
| Eliminada | 514c | (M) Salvador – San Luis de Macul | 119 | 6 |
| Eliminada | J01c | Carrascal – (M) San Pablo | 30 | 4 |
| Nueva | B46 | Juan Antonio Ríos – (M) La Moneda | 46 | 10 |

---

## 4. Pregunta 2: densidad de paraderos y diversidad de rutas por comuna

### 4.1 Comunas con mayor densidad

| Comuna | Paraderos/km² | Paraderos | Rutas | Rutas/km² | Desconexión |
|---|---:|---:|---:|---:|---:|
| San Ramón | 41,04 | 206 | 44 | 8,76 | 21,8 |
| Santiago | 30,77 | 633 | 141 | 6,85 | 19,8 |
| Lo Prado | 29,42 | 183 | 44 | 7,07 | 17,5 |
| Independencia | 29,07 | 143 | 30 | 6,10 | 22,5 |
| Conchalí | 27,85 | 261 | 41 | 4,38 | 24,3 |
| La Cisterna | 27,73 | 274 | 54 | 5,47 | 25,0 |
| Providencia | 26,98 | 307 | 80 | 7,03 | 28,3 |
| Cerro Navia | 26,18 | 244 | 35 | 3,76 | 22,4 |
| Lo Espejo | 24,44 | 185 | 33 | 4,36 | 23,6 |
| San Joaquín | 24,12 | 232 | 37 | 3,85 | 26,6 |

### 4.2 Comunas con más rutas distintas

| Comuna | Rutas | Paraderos | Densidad (paraderos/km²) |
|---|---:|---:|---:|
| Santiago | 141 | 633 | 30,77 |
| Providencia | 80 | 307 | 26,98 |
| Puente Alto | 78 | 1.003 | 11,62 |
| La Florida | 74 | 797 | 9,71 |
| Maipú | 71 | 901 | 6,92 |
| Estación Central | 69 | 282 | 21,27 |
| Las Condes | 63 | 449 | 5,02 |
| Peñalolén | 62 | 463 | 8,14 |
| San Bernardo | 57 | 690 | 4,33 |
| Huechuraba | 57 | 349 | 7,45 |

### 4.3 Relación entre densidad y rutas

- Correlación de Pearson entre densidad y número de rutas: **r ≈ 0,46**.
- Correlación de Spearman: **ρ ≈ 0,43**.
- Correlación entre paraderos absolutos y rutas: **r ≈ 0,78** (Spearman ≈ 0,86).

**Interpretación:** la densidad explica sólo una parte de la diversidad de rutas.
Comunas como **Santiago, Providencia y Estación Central** tienen muchas rutas por
paradero (0,22–0,26), mientras que comunas periféricas con alta densidad de
paraderos pueden tener menos rutas relativas. La oferta de rutas depende de la
posición en la red y de los corredores, no sólo de cuántos paraderos hay por km².

---

## 5. Pregunta 3: comunidades de rutas y redundancia

### 5.1 Comunidades detectadas

Se detectaron **18 comunidades** de rutas con Louvain sobre la proyección
ruta → ruta (arista si comparten ≥2 paraderos).

| Comunidad | Rutas | Paraderos únicos | Viajes/día | Ejemplos |
|---:|---:|---:|---:|---|
| 1 | 79 | 3.422 | 1.287 | 101, 106, 108, 109, 109n, 111, 113, 113c |
| 2 | 78 | 2.915 | 1.177 | 107, 107c, 116, 117, 117c, 201, 214, 219e |
| 3 | 72 | 2.703 | 1.259 | 102, 104, 114, 124, 204, 204n, 205, 207 |
| 4 | 71 | 2.453 | 1.073 | 401c, 402, 405c, 406, 406c, 407, 409, 411 |
| 5 | 55 | 2.267 | 873 | 201e, 203, 203n, 203c, 203e, 206, 206c, 208 |
| 6 | 29 | 1.257 | 451 | 105, 105c, 110, 110c, 119, 120, 121, 125 |
| 7 | 29 | 1.943 | 476 | 103, 227, 325, 403, 422, 505, 505c, 508 |
| 8 | 2 | 28 | 58 | MTN, MTR |

### 5.2 Pares de rutas que comparten más paraderos

| Ruta A | Ruta B | Paraderos compartidos | Jaccard |
|---|---|---:|---:|
| 406 | 426 | 158 | 0,790 |
| 506 | 506v | 151 | 0,712 |
| 204 | 204n | 141 | 0,834 |
| 302 | 302n | 138 | 0,926 |
| 401 | 421 | 135 | 0,507 |
| I10 | I10n | 134 | 0,784 |
| 201 | 264n | 126 | 0,462 |
| 502 | 542 | 122 | 0,601 |
| 505 | 513 | 118 | 0,358 |
| 510 | 516 | 117 | 0,616 |

**Lectura:** la red tiene una **columna vertebral** de rutas troncales que
comparten más de 100 paraderos, y variantes (n, c, v) que son casi el mismo
recorrido. Las comunidades 1–5 agrupan el 84 % de las rutas y muestran una alta
redundancia de corredores. Esto puede ser eficiente para frecuencia, pero también
implica que una interrupción en un corredor afecta a muchas rutas a la vez.

---

## 6. Pregunta 4: paraderos centrales alejados de hospitales

### 6.1 Ranking de criticidad

La criticidad combina **60 % centralidad (PageRank)** y **40 % distancia a
hospitales** (percentil). Los valores altos indican paraderos importantes para la
red y lejanos a un hospital.

| Paradero | Nombre | Comuna | Criticidad | PageRank | Hospital más cercano | Distancia |
|---|---|---|---|---:|---|---|---:|
| PF1110 | Quitalmahue / Aguas Abajo | Puente Alto | 98,25 | 0,00026476 | Hospital El Pino | 7.299 m |
| PF1108 | Acceso Sur Calet.-Norte / Pasaje 4 | Puente Alto | 98,21 | 0,00030071 | Sótero del Río | 7.164 m |
| PB568 | Av. Lo Marcoleta / Ntra. Sra. del Carmen | Quilicura | 98,02 | 0,00032533 | Félix Bulnes | 6.966 m |
| PB1595 | Av. Lo Marcoleta / Pquia. Jesús Obrero | Quilicura | 97,97 | 0,00028619 | Félix Bulnes | 6.970 m |
| PB1665 | Av. Lo Marcoleta / Altura 1400 | Quilicura | 97,85 | 0,00025397 | Félix Bulnes | 6.967 m |
| PB1666 | Av. Lo Marcoleta / Altura 1580 | Quilicura | 97,76 | 0,00023098 | Félix Bulnes | 6.995 m |
| PF1194 | Av. Juanita / Acceso Sur Calet.-Norte | Puente Alto | 97,59 | 0,00031946 | Sótero del Río | 6.637 m |
| PB448 | Parada 1 / (M) Ferrocarril | Quilicura | 97,43 | 0,00019877 | Félix Bulnes | 7.218 m |

### 6.2 Paraderos con mayor PageRank

| Paradero | Nombre | Comuna | PageRank | Rutas | Viajes/día |
|---|---|---|---|---:|---:|---:|
| PF494 | Av. Juanita / Río Cochiguas | Puente Alto | 0,00036783 | 14 | 128 |
| PE1282 | Parada / EIM Bellavista de La Florida | La Florida | 0,00035833 | 15 | 276 |
| PG1583 | Parada / EIM La Cisterna | La Cisterna | 0,00034373 | 19 | 339 |
| PG30 | Urmeneta / Covadonga | San Bernardo | 0,00033142 | 13 | 137 |
| PE151 | Parada 2 / (M) Vicente Valdés | La Florida | 0,00032981 | 13 | 121 |
| PB568 | Av. Lo Marcoleta / Ntra. Sra. del Carmen | Quilicura | 0,00032533 | 17 | 157 |
| PF1194 | Av. Juanita / Acceso Sur Calet.-Norte | Puente Alto | 0,00031946 | 1 | 11 |
| PD1439 | Av. Diagonal Las Torres / Álvaro Casanova | Peñalolén | 0,00031659 | 18 | 180 |

**Lectura:** los paraderos de **Quilicura (Lo Marcoleta)** y **Puente Alto
(Juanita / Acceso Sur)** son nodos relevantes del grafo y, al mismo tiempo, están
a 6,6–7,3 km de un hospital. Son candidatos naturales para mejorar la
conectividad hacia servicios de salud, ya sea con recorridos directos o con
transbordos protegidos.

---

## 7. Zonas más desconectadas (aporte adicional)

### 7.1 Top de celdas

| Comuna | Score | Paradero más cercano | Clase de acceso | Razones principales |
|---|---:|---:|---|---|
| Paine | 100,0 | 3.562 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Lo Barnechea | 100,0 | 3.708 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Paine | 100,0 | 3.907 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Paine | 100,0 | 3.841 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Paine | 100,0 | 3.840 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Paine | 100,0 | 3.903 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Lo Barnechea | 100,0 | 2.252 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Lo Barnechea | 100,0 | 2.436 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Lo Barnechea | 100,0 | 2.701 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |
| Colina | 100,0 | 3.026 m | Sin cobertura (>1.500 m) | Lejanía a paraderos · baja densidad |

Del top 40 de zonas, **19 están en Lo Barnechea**, **16 en Paine** y **5 en
Colina**. Son zonas de expansión urbana o rurales donde la grilla de 500 m
captura grandes paños sin paraderos.

### 7.2 Comunas con mayor brecha de cobertura

| Comuna | Celdas sin 400 m | Paraderos | Celdas analizadas | Área analizada |
|---|---:|---:|---:|---:|
| San José de Maipo | 100,0 % | 0 | 8 | 2,0 km² |
| Peñaflor | 100,0 % | 0 | 33 | 8,2 km² |
| Paine | 99,2 % | 3 | 358 | 89,5 km² |
| Calera de Tango | 98,3 % | 8 | 175 | 43,8 km² |
| Buin | 97,2 % | 9 | 424 | 106,0 km² |
| Pirque | 90,2 % | 60 | 306 | 76,5 km² |
| Colina | 89,0 % | 19 | 146 | 36,5 km² |
| Lampa | 87,6 % | 61 | 250 | 62,5 km² |
| Padre Hurtado | 82,2 % | 70 | 152 | 38,0 km² |
| Lo Barnechea | 67,9 % | 209 | 274 | 68,5 km² |

> **Precaución:** San José de Maipo y Peñaflor no tienen paraderos propios, pero
> sí celdas analizadas porque sus centroides están a ≤4 km de paraderos de comunas
> vecinas. Su 100 % de brecha es correcto para esas celdas, pero no debe leerse
> como “toda la comuna está desconectada”.

---

## 8. Comparación de feeds

| Indicador | Histórico (29-08-2026) | Vigente (14-11-2026) | Δ |
|---|---:|---:|---:|
| Paraderos | 12.456 | 12.497 | +41 |
| Rutas | 427 | 425 | −2 |
| Viajes activos | 10.621 | 10.609 | −12 |
| `stop_times` | 459.928 | 460.194 | +266 |
| Paraderos comunes | — | 12.443 | — |
| Paraderos eliminados | — | 13 | — |
| Paraderos nuevos | — | 54 | — |
| Paraderos con rutas perdidas | — | 234 | — |
| Pares paradero–ruta perdidos | — | 248 | — |
| Paraderos con rutas ganadas | — | 55 | — |
| Rutas eliminadas | — | 3 | — |
| Rutas nuevas | — | 1 | — |
| Rutas modificadas | — | 68 | — |

La red es **muy estable** en tamaño: menos de 0,4 % de los paraderos cambia y
los viajes varían en −12. Los cambios se concentran en rutas específicas y en el
corredor del centro de Santiago, no en una reorganización masiva.

---

## 9. Limitaciones

1. **Feed estático:** no hay retrasos, cancelaciones ni frecuencias reales.
2. **Cobertura euclidiana:** no considera veredas, barreras, pendientes ni
   accesibilidad universal.
3. **Grilla regular:** una celda de 500 m puede mezclar usos de suelo distintos.
4. **Umbral de 4 km:** las comunas rurales extremas quedan fuera del análisis;
   9 comunas no tienen celdas.
5. **Betweenness aproximado:** 120 muestras; puede variar levemente con otra
   semilla o tamaño de muestra.
6. **Hospitales:** no se pondera por capacidad, especialidad ni urgencias
   efectivas.
7. **Comparación:** los cambios entre feeds pueden deberse a ajustes
   operacionales, no sólo a desvíos; la frecuencia perdida es una aproximación.
8. **Índice:** es una herramienta de priorización, no una medida normativa de
   equidad.

---

## 10. Conclusiones

- El **borde urbano** concentra la desconexión: Paine, Lo Barnechea, Colina y
  comunas rurales tienen las celdas con mayor índice y menor cobertura.
- La **densidad de paraderos** no basta para explicar la oferta de rutas; la
  posición en la red y los corredores importan tanto o más.
- La red tiene **alta redundancia** en sus comunidades principales, lo que da
  frecuencia pero también vulnerabilidad sistémica.
- Los paraderos de **Quilicura y Puente Alto** son los más críticos por
  centralidad y lejanía a hospitales.
- La comparación de feeds muestra una red **estable en tamaño**, con cambios
  localizados en rutas y paradas del centro.
- El dashboard permite **priorizar** zonas y paraderos para futuras mejoras de
  cobertura, frecuencia o acceso a salud.

---

## Anexo: reproducción

```powershell
python -m pmd download
python -m pmd validate
python -m pmd build
python -m pmd serve
```

Salidas principales en `web/data/` y metadatos de ejecución en
`data/processed/run_metadata.json`.

---

## Referencias

- Directorio de Transporte Público Metropolitano (DTPM). *GTFS vigente*.
  <https://www.dtpm.cl/index.php/gtfs-vigente>
- DEIS-MINSAL. *Establecimientos de salud vigentes*. <https://datos.gob.cl>
- `fcortes/Chile-GeoJSON`. *Comunas de Chile*. <https://github.com/fcortes/Chile-GeoJSON>
- PostGIS. *Spatial and Geographic Objects for PostgreSQL*. <https://postgis.net>
- Neo4j. *Graph Database Platform*. <https://neo4j.com>
- NetworkX. *Network Analysis in Python*. <https://networkx.org>
- Blondel, V. D., Guillaume, J.-L., Lambiotte, R., & Lefebvre, E. (2008).
  Fast unfolding of communities in large networks. *Journal of Statistical
  Mechanics: Theory and Experiment*, 2008(10), P10008.
- Page, L., Brin, S., Motwani, R., & Winograd, T. (1999). *The PageRank
  Citation Ranking: Bringing Order to the Web*. Stanford InfoLab.
