"""Diapositivas 1 a 7: apertura, contexto, datos y metodología geoespacial."""

from __future__ import annotations

from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from .theme import (
    AMBER, BG, BORDER, CARD, CARD2, CYAN, DARK, GREEN, LIME, MUTED, ORANGE,
    PINK, RED, TEXT, VIOLET, add_bg, add_bullets, add_code, add_rect, add_table,
    add_text, blend, chip, content_slide, kpi_card, rgb, set_notes,
)


def _connector(slide, x1, y1, x2, y2, color=BORDER, width=1.0):
    c = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    return c


# ---------------------------------------------------------------------------
# 1 · Portada
# ---------------------------------------------------------------------------
def slide_portada(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)

    # Círculos decorativos
    add_rect(slide, 9.2, -1.6, 5.4, 5.4, fill=blend(BG, CYAN, 0.045), shape=MSO_SHAPE.OVAL)
    add_rect(slide, 11.0, 3.3, 3.3, 3.3, fill=blend(BG, VIOLET, 0.06), shape=MSO_SHAPE.OVAL)
    add_rect(slide, 8.7, 4.9, 1.6, 1.6, fill=blend(BG, CYAN, 0.09), shape=MSO_SHAPE.OVAL)

    # Mini red de nodos
    nodes = {
        "a": (9.85, 2.15, 0.22, CYAN),
        "b": (11.0, 2.55, 0.16, MUTED),
        "c": (10.4, 3.35, 0.30, CYAN),
        "d": (11.55, 3.45, 0.18, GREEN),
        "e": (9.95, 4.2, 0.16, MUTED),
        "f": (11.15, 4.35, 0.24, VIOLET),
        "g": (12.05, 2.9, 0.14, MUTED),
    }
    links = [("a", "b"), ("a", "c"), ("b", "c"), ("b", "g"), ("c", "d"),
             ("c", "e"), ("d", "f"), ("e", "f"), ("c", "f"), ("d", "g")]
    for u, v in links:
        x1, y1 = nodes[u][0] + nodes[u][2] / 2, nodes[u][1] + nodes[u][2] / 2
        x2, y2 = nodes[v][0] + nodes[v][2] / 2, nodes[v][1] + nodes[v][2] / 2
        _connector(slide, x1, y1, x2, y2, color=blend(BORDER, BG, 0.25), width=1.1)
    for _, (x, y, d, color) in nodes.items():
        add_rect(slide, x, y, d, d, fill=color, shape=MSO_SHAPE.OVAL)

    add_text(slide, 0.9, 1.3, 9.0, 0.3, "PROYECTO SEMESTRAL · PROCESAMIENTO MASIVO DE DATOS",
             size=11, color=CYAN, bold=True)
    add_text(slide, 0.85, 1.72, 9.5, 1.2, "Santiago en Red", size=55, color=TEXT, bold=True)
    add_rect(slide, 0.9, 3.0, 1.3, 0.07, fill=CYAN, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 0.9, 3.25, 8.6, 0.95,
             "Cobertura y conectividad de la Red\nMetropolitana de Movilidad",
             size=21, color=MUTED, line_spacing=1.05)
    add_text(slide, 0.9, 4.55, 8.0, 0.35, "Diego Peña  ·  Benjamín Felipe Tello Valdivia",
             size=14, color=TEXT, bold=True)
    add_text(slide, 0.9, 4.95, 8.0, 0.3, "Procesamiento Masivo de Datos · 2026",
             size=12, color=MUTED)

    x = 0.9
    for label, color in [("GTFS", CYAN), ("PostGIS", GREEN), ("Neo4j", VIOLET),
                         ("Leaflet", AMBER), ("FastAPI", PINK)]:
        x += chip(slide, x, 5.75, label, color=color) + 0.14

    add_text(slide, 0.9, 6.65, 8.0, 0.3,
             "12.497 paraderos · 425 rutas · 6.213 celdas de 500 m",
             size=10.5, color=blend(MUTED, BG, 0.15))
    set_notes(
        slide,
        "Buenos días. Presentamos Santiago en Red, un proyecto que cruza el GTFS "
        "del transporte público con datos geoespaciales y de red para responder "
        "qué zonas están más desconectadas y qué paraderos son más críticos.",
    )
    return slide


# ---------------------------------------------------------------------------
# 2 · Agenda
# ---------------------------------------------------------------------------
def slide_agenda(prs):
    slide = content_slide(prs, "01 · Contenido", "Lo que veremos",
                          "De la pregunta inicial al tablero interactivo")
    items = [
        ("Problema y objetivos", "La pregunta que motiva el análisis"),
        ("Datos y arquitectura", "GTFS, comunas, hospitales y pipeline"),
        ("Metodología", "Grilla de 500 m + grafo de la red"),
        ("Dashboard", "Mapa interactivo, filtros y API"),
        ("Resultados", "Cobertura, centralidad y comparación"),
        ("PostGIS y Neo4j", "Dos familias, dos motores"),
        ("Cierre", "Reproducibilidad, límites y conclusiones"),
    ]
    positions = [(0.9, 1.8), (0.9, 2.62), (0.9, 3.44), (0.9, 4.26),
                 (6.85, 1.8), (6.85, 2.62), (6.85, 3.44)]
    for i, ((title, desc), (x, y)) in enumerate(zip(items, positions), start=1):
        add_rect(slide, x, y, 0.62, 0.62, fill=CARD, line=BORDER, radius=0.16)
        add_text(slide, x, y + 0.1, 0.62, 0.42, f"{i:02d}", size=15, color=CYAN,
                 bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, x + 0.85, y + 0.02, 4.6, 0.32, title, size=15.5, color=TEXT, bold=True)
        add_text(slide, x + 0.85, y + 0.34, 4.6, 0.28, desc, size=10.5, color=MUTED)

    add_rect(slide, 6.85, 4.35, 5.6, 1.55, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 7.1, 4.55, 5.1, 0.3, "Resultado esperado", size=11, color=CYAN, bold=True)
    add_text(slide, 7.1, 4.9, 5.1, 0.8,
             "Un tablero reproducible que prioriza zonas y paraderos para mejorar "
             "cobertura, frecuencia y acceso a salud.",
             size=13, color=TEXT, line_spacing=1.1)
    set_notes(slide, "El recorrido tiene siete partes: problema, datos, método, tablero, "
                     "resultados, las dos familias del curso y cierre.")
    return slide


# ---------------------------------------------------------------------------
# 3 · El problema
# ---------------------------------------------------------------------------
def slide_problema(prs):
    slide = content_slide(prs, "02 · Problema", "La pregunta que guía el proyecto")
    add_rect(slide, 0.72, 1.62, 11.9, 1.45, fill=CARD, line=BORDER, radius=0.08)
    add_rect(slide, 0.72, 1.62, 0.09, 1.45, fill=CYAN, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 1.05, 1.8, 11.2, 1.1,
             "¿Qué zonas de Santiago están más desconectadas del transporte público "
             "y qué paraderos son más críticos para la red?",
             size=22, color=TEXT, bold=True, line_spacing=1.05)

    cards = [
        ("43,3 %", "del área analizada queda a ≤ 400 m de un paradero", AMBER),
        ("31,2 %", "queda a más de 1.500 m: sin cobertura peatonal", RED),
        ("9", "comunas rurales quedan fuera de la grilla analizada", ORANGE),
    ]
    for i, (value, label, color) in enumerate(cards):
        x = 0.72 + i * 4.03
        add_rect(slide, x, 3.35, 3.82, 1.85, fill=CARD, line=BORDER, radius=0.1)
        add_text(slide, x + 0.25, 3.52, 3.3, 0.55, value, size=32, color=color, bold=True)
        add_text(slide, x + 0.25, 4.12, 3.3, 0.85, label, size=12, color=TEXT, line_spacing=1.12)

    add_rect(slide, 0.72, 5.5, 11.9, 1.15, fill=blend(BG, CYAN, 0.05), line=BORDER, radius=0.08)
    add_text(slide, 0.98, 5.66, 11.4, 0.85,
             "La cobertura no es solo un problema de cantidad de paraderos: también "
             "importa la diversidad de rutas, la frecuencia y la distancia a servicios "
             "de salud. Por eso el proyecto combina una mirada geoespacial con una de grafo.",
             size=13, color=MUTED, line_spacing=1.12)
    set_notes(slide, "La pregunta tiene dos partes: dónde falta cobertura y qué nodos son "
                     "críticos. Los tres datos muestran que la brecha es grande y territorial.")
    return slide


# ---------------------------------------------------------------------------
# 4 · Objetivos
# ---------------------------------------------------------------------------
def slide_objetivos(prs):
    slide = content_slide(prs, "03 · Objetivos", "Qué construimos y para qué")
    add_rect(slide, 0.72, 1.7, 4.7, 2.35, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 0.98, 1.88, 4.2, 0.3, "OBJETIVO GENERAL", size=10.5, color=CYAN, bold=True)
    add_text(slide, 0.98, 2.22, 4.2, 1.7,
             "Construir un pipeline reproducible y un tablero interactivo que "
             "identifiquen zonas desconectadas y paraderos críticos de la red, "
             "combinando datos GTFS, geoespaciales y de grafo.",
             size=14, color=TEXT, line_spacing=1.12)

    add_rect(slide, 5.75, 1.7, 6.85, 4.95, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 6.0, 1.88, 6.3, 0.3, "OBJETIVOS ESPECÍFICOS", size=10.5, color=CYAN, bold=True)
    objetivos = [
        ("Integrar", "GTFS vigente e histórico con comunas y hospitales."),
        ("Medir", "cobertura a 400 / 800 / 1.500 m y un índice de desconexión 0–100."),
        ("Modelar", "la red como grafo: centralidad, comunidades y transbordos."),
        ("Comparar", "feeds para detectar paraderos y rutas que cambiaron."),
        ("Publicar", "dashboard, API y cargas en PostGIS y Neo4j."),
    ]
    y = 2.3
    for i, (lead, desc) in enumerate(objetivos, start=1):
        add_rect(slide, 6.0, y, 0.42, 0.42, fill=CARD2, line=BORDER, radius=0.2)
        add_text(slide, 6.0, y + 0.06, 0.42, 0.3, str(i), size=11, color=CYAN, bold=True,
                 align=PP_ALIGN.CENTER)
        add_text(slide, 6.55, y - 0.02, 5.8, 0.3, lead, size=13.5, color=TEXT, bold=True)
        add_text(slide, 6.55, y + 0.3, 5.8, 0.3, desc, size=11, color=MUTED)
        y += 0.82
    set_notes(slide, "El objetivo general es el tablero; los específicos son las cinco piezas "
                     "técnicas que lo hacen posible.")
    return slide


# ---------------------------------------------------------------------------
# 5 · Datos y fuentes
# ---------------------------------------------------------------------------
def slide_datos(prs):
    slide = content_slide(prs, "04 · Datos", "Insumos y escala del análisis",
                          "Todo sale de fuentes públicas y se descarga con el pipeline")
    sources = [
        ("GTFS DTPM", "Feed vigente 14-11-2026", CYAN),
        ("GTFS DTPM", "Feed histórico 29-08-2026", VIOLET),
        ("Comunas RM", "52 comunas · GeoJSON", GREEN),
        ("Hospitales", "45 establecimientos DEIS-MINSAL", PINK),
    ]
    for i, (name, desc, color) in enumerate(sources):
        x = 0.72 + i * 3.02
        add_rect(slide, x, 1.72, 2.84, 1.15, fill=CARD, line=BORDER, radius=0.1)
        add_rect(slide, x + 0.22, 1.92, 0.08, 0.62, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, x + 0.45, 1.9, 2.25, 0.3, name, size=13, color=TEXT, bold=True)
        add_text(slide, x + 0.45, 2.24, 2.25, 0.5, desc, size=10.5, color=MUTED, line_spacing=1.08)

    # KPIs
    kpis = [
        ("12.497", "paraderos con coordenadas", CYAN),
        ("425", "rutas activas", GREEN),
        ("10.609", "viajes en miércoles representativo", AMBER),
        ("460.194", "registros stop_times activos", VIOLET),
    ]
    for i, (value, label, color) in enumerate(kpis):
        kpi_card(slide, 0.72 + i * 3.02, 3.22, 2.84, 1.25, value, label, color=color)

    add_rect(slide, 0.72, 4.82, 11.9, 1.75, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 0.98, 5.0, 11.35, 0.3, "Decisiones de datos", size=11, color=CYAN, bold=True)
    add_bullets(slide, 0.98, 5.38, 5.4, 1.05, [
        "Miércoles como día laboral representativo.",
        "Servicios activos según calendar y calendar_dates.",
    ], size=11.5, gap=4)
    add_bullets(slide, 6.75, 5.38, 5.6, 1.05, [
        "Paraderos de embarque filtrados (location_type = 0).",
        "Distancias en UTM 19S, no en grados.",
    ], size=11.5, gap=4)
    set_notes(slide, "Usamos el feed vigente y el histórico anterior. Además de los paraderos, "
                     "incorporamos comunas y hospitales para medir cobertura y acceso a salud.")
    return slide


# ---------------------------------------------------------------------------
# 6 · Arquitectura
# ---------------------------------------------------------------------------
def slide_arquitectura(prs):
    slide = content_slide(prs, "05 · Arquitectura", "Del dato crudo al tablero",
                          "Un pipeline en Python y cuatro salidas publicables")
    # Fuentes
    for i, (name, color) in enumerate([("GTFS DTPM", CYAN), ("Comunas", GREEN),
                                       ("Hospitales", PINK)]):
        y = 1.85 + i * 0.92
        add_rect(slide, 0.75, y, 1.95, 0.68, fill=CARD, line=BORDER, radius=0.1)
        add_rect(slide, 0.75, y, 0.07, 0.68, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, 0.95, y + 0.16, 1.65, 0.36, name, size=11, color=TEXT, bold=True,
                 align=PP_ALIGN.CENTER)

    # Flechas
    for y in [2.19, 3.11, 4.03]:
        add_rect(slide, 2.83, y - 0.11, 0.42, 0.22, fill=blend(BG, CYAN, 0.65),
                 shape=MSO_SHAPE.RIGHT_ARROW)

    # Pipeline
    add_rect(slide, 3.38, 1.7, 2.75, 2.9, fill=CARD2, line=CYAN, line_w=1.2, radius=0.1)
    add_text(slide, 3.58, 1.86, 2.35, 0.3, "PIPELINE PYTHON", size=10, color=CYAN,
             bold=True, align=PP_ALIGN.CENTER)
    add_text(slide, 3.55, 2.2, 2.4, 0.55, "pandas · GeoPandas\nShapely · NetworkX",
             size=12, color=TEXT, bold=True, align=PP_ALIGN.CENTER, line_spacing=1.1)
    add_text(slide, 3.55, 2.9, 2.4, 1.5,
             "Descarga · limpia\nfiltra servicios\ncalcula grilla y grafo\nexporta artefactos",
             size=11, color=MUTED, align=PP_ALIGN.CENTER, line_spacing=1.2)

    add_rect(slide, 6.2, 3.0, 0.42, 0.22, fill=blend(BG, CYAN, 0.65), shape=MSO_SHAPE.RIGHT_ARROW)

    # Salidas
    outputs = [
        ("Dashboard Leaflet", "Mapa interactivo", CYAN),
        ("API FastAPI", "JSON + /docs", GREEN),
        ("PostGIS", "SQL geoespacial", AMBER),
        ("Neo4j", "Cypher + grafo", VIOLET),
    ]
    for i, (name, desc, color) in enumerate(outputs):
        x = 6.75 + (i % 2) * 2.92
        y = 1.72 + (i // 2) * 1.55
        add_rect(slide, x, y, 2.72, 1.25, fill=CARD, line=BORDER, radius=0.1)
        add_rect(slide, x, y, 0.07, 1.25, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, x + 0.2, y + 0.2, 2.4, 0.35, name, size=12.5, color=TEXT, bold=True)
        add_text(slide, x + 0.2, y + 0.62, 2.4, 0.35, desc, size=10.5, color=MUTED)

    add_rect(slide, 0.72, 5.05, 11.9, 1.55, fill=blend(BG, GREEN, 0.05), line=BORDER, radius=0.1)
    add_text(slide, 0.98, 5.2, 11.35, 0.3, "REPRODUCIBLE POR DISEÑO", size=10.5,
             color=GREEN, bold=True)
    add_text(slide, 0.98, 5.55, 5.4, 0.9,
             "El dashboard funciona sin Docker con el entorno local y artefactos estáticos.",
             size=12, color=TEXT, line_spacing=1.1)
    add_text(slide, 6.75, 5.55, 5.6, 0.9,
             "Docker Compose levanta app + PostGIS + Neo4j y ejecuta pipeline y loader "
             "bajo demanda.",
             size=12, color=TEXT, line_spacing=1.1)
    set_notes(slide, "El pipeline recibe tres fuentes, calcula la grilla y el grafo, y publica "
                     "artefactos. El dashboard y la API los consumen; PostGIS y Neo4j permiten "
                     "las mismas consultas en SQL y Cypher.")
    return slide


# ---------------------------------------------------------------------------
# 7 · Metodología geoespacial
# ---------------------------------------------------------------------------
def slide_geo(prs):
    slide = content_slide(prs, "06 · Metodología geoespacial",
                          "Grilla de 500 m y cobertura peatonal",
                          "El área se discretiza para comparar zonas homogéneas")
    add_bullets(slide, 0.75, 1.75, 6.2, 3.5, [
        "Grilla regular de 500 × 500 m sobre la Región Metropolitana.",
        "Centroides proyectados a UTM 19S para medir en metros.",
        "Cada celda se asocia a la comuna que la contiene.",
        "Solo se analizan celdas a ≤ 4 km de un paradero.",
        "Cobertura: distancia euclidiana al paradero más cercano.",
        "Umbrales de caminata: 400 m, 800 m y 1.500 m.",
    ], size=14.5, gap=10)

    add_text(slide, 7.4, 1.72, 4.9, 0.3, "COBERTURA DEL ÁREA ANALIZADA", size=10.5,
             color=CYAN, bold=True)
    rows = [
        ("≤ 400 m", 43.3, GREEN, "5 min a pie"),
        ("≤ 800 m", 55.2, AMBER, "10 min a pie"),
        ("≤ 1.500 m", 68.8, ORANGE, "15 min a pie"),
    ]
    y = 2.15
    for label, pct, color, note in rows:
        add_text(slide, 7.4, y, 1.3, 0.28, label, size=10.5, color=TEXT, bold=True)
        add_text(slide, 10.9, y, 1.4, 0.28, f"{pct:.1f} %".replace(".", ","), size=13,
                 color=color, bold=True, align=PP_ALIGN.RIGHT)
        add_rect(slide, 7.4, y + 0.34, 4.9, 0.28, fill=CARD2, shape=MSO_SHAPE.RECTANGLE)
        add_rect(slide, 7.4, y + 0.34, 4.9 * pct / 100, 0.28, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, 7.4, y + 0.66, 4.9, 0.22, note, size=8.8, color=MUTED)
        y += 1.02

    add_rect(slide, 7.4, 5.5, 4.9, 1.05, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 7.65, 5.65, 4.45, 0.75,
             "Más de la mitad del área analizada queda a más de 400 m de un paradero.",
             size=12.5, color=TEXT, line_spacing=1.1)
    add_text(slide, 0.75, 5.65, 6.2, 0.9,
             "Área analizada: 1.553,2 km²  ·  Celdas: 6.213  ·  9 comunas sin celdas por el umbral de 4 km.",
             size=10.5, color=MUTED, line_spacing=1.15)
    set_notes(slide, "La grilla permite comparar zonas del mismo tamaño. La cobertura cae "
                     "rápido: solo 43% está a 400 metros y 31% queda a más de 1.500 metros.")
    return slide
