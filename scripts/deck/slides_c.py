"""Diapositivas 15 a 21: hallazgos finales, bases, cierre y conclusiones."""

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
# 15 · Paraderos críticos
# ---------------------------------------------------------------------------
def slide_criticos(prs):
    slide = content_slide(prs, "14 · Resultados", "Paraderos críticos",
                          "Importancia en la red + lejanía a un hospital")
    add_rect(slide, 0.72, 1.62, 11.9, 0.72, fill=CARD, line=BORDER, radius=0.08)
    add_text(slide, 0.98, 1.76, 11.4, 0.45,
             "Criticidad = 60 % PageRank  +  40 % lejanía al hospital más cercano",
             size=15, color=TEXT, bold=True)

    headers = ["Paradero", "Comuna", "Criticidad", "Hospital"]
    rows = [
        ["PF1110 · Quitalmahue", "Puente Alto", "98,25", "7,3 km"],
        ["PF1108 · Acceso Sur", "Puente Alto", "98,21", "7,2 km"],
        ["PB568 · Lo Marcoleta", "Quilicura", "98,02", "7,0 km"],
        ["PB1595 · Lo Marcoleta", "Quilicura", "97,97", "7,0 km"],
        ["PB1665 · Lo Marcoleta", "Quilicura", "97,85", "7,0 km"],
        ["PF1194 · Av. Juanita", "Puente Alto", "97,59", "6,6 km"],
    ]
    add_table(slide, 0.72, 2.55, 7.15, 2.75, headers, rows,
              [2.75, 1.35, 1.15, 1.25],
              aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
              font_size=10.5, header_size=10, first_col_bold=True)

    add_rect(slide, 8.1, 2.55, 4.5, 2.75, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 8.35, 2.7, 4.0, 0.3, "LECTURA", size=10.5, color=CYAN, bold=True)
    add_text(slide, 8.35, 3.02, 4.0, 2.1,
             "Quilicura (Lo Marcoleta) y Puente Alto (Juanita / Acceso Sur) "
             "son nodos relevantes del grafo y están a 6,6–7,3 km de un hospital.\n\n"
             "Son candidatos naturales para recorridos directos o transbordos protegidos.",
             size=11.5, color=TEXT, line_spacing=1.12)

    add_rect(slide, 0.72, 5.55, 11.9, 0.95, fill=blend(BG, VIOLET, 0.05), line=BORDER, radius=0.08)
    add_text(slide, 0.98, 5.68, 11.4, 0.7,
             "Mayor PageRank: PF494 (Puente Alto), PE1282 (La Florida) y PG1583 (La Cisterna). "
             "Son paraderos con 14–19 rutas y alta centralidad.",
             size=11, color=MUTED, line_spacing=1.1)
    set_notes(slide, "La criticidad combina PageRank y distancia a hospitales. Los casos más "
                     "claros son Quilicura y Puente Alto: son centrales para la red y están a más "
                     "de 6,6 km de un hospital.")
    return slide


# ---------------------------------------------------------------------------
# 16 · Comparación de feeds
# ---------------------------------------------------------------------------
def slide_comparacion(prs):
    slide = content_slide(prs, "15 · Resultados", "Comparación de feeds",
                          "Agosto 2026 vs. noviembre 2026: una red estable en tamaño")
    cards = [
        ("13", "paraderos eliminados", RED),
        ("54", "paraderos nuevos", GREEN),
        ("234", "perdieron rutas directas", ORANGE),
        ("248", "pares paradero–ruta perdidos", AMBER),
        ("3 + 1", "rutas eliminadas / nueva", VIOLET),
        ("68", "rutas modificadas", CYAN),
    ]
    for i, (value, label, color) in enumerate(cards):
        x = 0.72 + (i % 3) * 4.0
        y = 1.65 + (i // 3) * 1.08
        kpi_card(slide, x, y, 3.82, 0.98, value, label, color=color)

    headers = ["Indicador", "Histórico", "Vigente", "Δ"]
    rows = [
        ["Paraderos", "12.456", "12.497", "+41"],
        ["Rutas", "427", "425", "−2"],
        ["Viajes activos", "10.621", "10.609", "−12"],
    ]
    add_table(slide, 0.72, 4.05, 6.3, 1.5, headers, rows,
              [2.4, 1.35, 1.3, 0.9],
              aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
              font_size=11, header_size=10, first_col_bold=True)

    add_rect(slide, 7.35, 4.05, 5.25, 1.55, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 7.6, 4.18, 4.8, 0.3, "LECTURA", size=10.5, color=CYAN, bold=True)
    add_text(slide, 7.6, 4.5, 4.8, 1.0,
             "Menos del 0,4 % de los paraderos cambia. Las pérdidas se concentran en "
             "el corredor Hermanos Amunátegui / Tarapacá, en el centro.",
             size=10.8, color=TEXT, line_spacing=1.08)

    add_rect(slide, 0.72, 5.8, 11.9, 0.75, fill=blend(BG, AMBER, 0.06), line=BORDER, radius=0.08)
    add_text(slide, 0.98, 5.92, 11.4, 0.5,
             "Advertencia: se comparan feeds 2026 (14-11 vs. 29-08), no el evento exacto de "
             "los desvíos de diciembre de 2025.",
             size=10.5, color=AMBER, line_spacing=1.05)
    set_notes(slide, "La red es muy estable: 13 paraderos eliminados y 54 nuevos. 234 paraderos "
                     "perdieron rutas directas, sobre todo en el centro. La comparación reproduce "
                     "la metodología, pero no es el evento de diciembre de 2025.")
    return slide


# ---------------------------------------------------------------------------
# 17 · PostGIS + Neo4j
# ---------------------------------------------------------------------------
def slide_bases(prs):
    slide = content_slide(prs, "16 · Familias del curso", "PostGIS y Neo4j",
                          "Los mismos resultados vistos como geometría y como topología")
    cards = [
        ("PostGIS", "PostgreSQL 16 + PostGIS 3.4", GREEN, [
            "12.497 paraderos",
            "6.213 zonas de 500 m",
            "731 geometrías de rutas",
            "52 comunas · 45 hospitales",
        ], ["SELECT count(*) FROM stops;",
            "SELECT cell_id, score FROM zones",
            "ORDER BY score DESC LIMIT 10;"]),
        ("Neo4j", "Neo4j 5.26 Community", VIOLET, [
            "Stop 12.497 · Route 425",
            "Zone 6.213 · Commune 52",
            "NEXT 16.168 · STOPS_AT 40.313",
            "TRANSFER 85.296 (≤ 300 m)",
        ], ["MATCH (s:Stop)",
            "RETURN count(s) AS paraderos;"]),
    ]
    for i, (name, tech, color, bullets, code) in enumerate(cards):
        x = 0.72 + i * 6.06
        add_rect(slide, x, 1.7, 5.82, 4.85, fill=CARD, line=BORDER, radius=0.1)
        add_rect(slide, x, 1.7, 5.82, 0.08, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, x + 0.28, 1.92, 5.2, 0.4, name, size=20, color=color, bold=True)
        add_text(slide, x + 0.28, 2.32, 5.2, 0.28, tech, size=9.8, color=MUTED)
        add_bullets(slide, x + 0.28, 2.72, 5.2, 1.85, bullets, size=11, gap=6,
                    marker_color=color)
        add_code(slide, x + 0.28, 4.65, 5.25, 1.2, code, size=9.5)

    add_rect(slide, 0.72, 6.72, 11.9, 0.01, fill=BORDER, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 0.72, 6.78, 11.9, 0.2,
             "Mismos datos, dos motores: SQL para geometría y proximidad; Cypher para caminos, "
             "centralidad y comunidades.",
             size=9.5, color=MUTED)
    set_notes(slide, "PostGIS guarda puntos, líneas y polígonos y permite consultas de proximidad. "
                     "Neo4j guarda paraderos, rutas y transbordos y permite PageRank, betweenness y "
                     "comunidades. Los resultados son consistentes entre ambos.")
    return slide


# ---------------------------------------------------------------------------
# 18 · Reproducibilidad
# ---------------------------------------------------------------------------
def slide_repro(prs):
    slide = content_slide(prs, "17 · Reproducibilidad", "Cómo ejecutarlo",
                          "Docker para todo el stack o Python local para el tablero")
    # Docker
    add_rect(slide, 0.72, 1.7, 5.85, 3.5, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 0.98, 1.85, 5.3, 0.3, "DOCKER · RECOMENDADO", size=10.5, color=CYAN, bold=True)
    add_code(slide, 0.98, 2.22, 5.3, 1.55, [
        "docker compose up -d --build",
        "",
        "# cargar PostGIS + Neo4j",
        "docker compose --profile tools run \\",
        "  --rm loader",
    ], size=10.5)
    add_text(slide, 0.98, 3.95, 5.3, 1.1,
             "Levanta dashboard, API, PostGIS y Neo4j. La primera vez descarga el GTFS "
             "y genera los artefactos automáticamente.",
             size=11, color=MUTED, line_spacing=1.1)

    # Local
    add_rect(slide, 6.75, 1.7, 5.85, 3.5, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 7.0, 1.85, 5.3, 0.3, "LOCAL · SIN DOCKER", size=10.5, color=GREEN, bold=True)
    add_code(slide, 7.0, 2.22, 5.3, 1.55, [
        ".\\scripts\\setup.ps1",
        ".\\scripts\\run_pipeline.ps1",
        ".\\scripts\\serve.ps1",
        "",
        "python -m pmd build",
    ], size=10.5, color="BBF7D0")
    add_text(slide, 7.0, 3.95, 5.3, 1.1,
             "El dashboard funciona con los artefactos estáticos. PostGIS y Neo4j son "
             "cargas opcionales para inspeccionar los resultados.",
             size=11, color=MUTED, line_spacing=1.1)

    add_rect(slide, 0.72, 5.42, 11.9, 1.35, fill=blend(BG, CYAN, 0.05), line=BORDER, radius=0.1)
    add_text(slide, 0.98, 5.55, 6.0, 0.3, "SALIDAS", size=9.5, color=CYAN, bold=True)
    add_text(slide, 0.98, 5.85, 5.6, 0.8,
             "web/data/*.geojson · summary.json\nAPI en /docs · metadatos en data/processed/",
             size=10.5, color=TEXT, line_spacing=1.15)
    add_text(slide, 6.9, 5.7, 5.5, 0.3, "REPOSITORIO", size=9.5, color=CYAN, bold=True)
    add_text(slide, 6.9, 6.0, 5.5, 0.55,
             "github.com/BenjaminT-byte/pmd-santiago-en-red",
             size=11, color=TEXT, bold=True, font="Consolas")
    set_notes(slide, "Todo se reproduce con Docker Compose o con Python local. El pipeline "
                     "descarga datos, construye artefactos y el dashboard los sirve. La API queda "
                     "en /docs y el repositorio está en GitHub.")
    return slide


# ---------------------------------------------------------------------------
# 19 · Limitaciones
# ---------------------------------------------------------------------------
def slide_limitaciones(prs):
    slide = content_slide(prs, "18 · Límites", "Limitaciones que conviene declarar")
    limits = [
        ("GTFS estático", "No hay retrasos, cancelaciones ni frecuencias reales.", AMBER),
        ("Cobertura euclidiana", "No considera veredas, pendientes ni accesibilidad universal.", ORANGE),
        ("Grilla regular", "Una celda de 500 m puede mezclar usos de suelo distintos.", CYAN),
        ("Umbral de 4 km", "9 comunas rurales quedan sin celdas analizadas.", RED),
        ("Betweenness aproximado", "120 muestras: puede variar con otra semilla o tamaño.", VIOLET),
        ("Comparación operacional", "Los cambios de feed no son solo desvíos; la frecuencia es aproximada.", PINK),
    ]
    for i, (title, desc, color) in enumerate(limits):
        x = 0.72 + (i % 3) * 4.0
        y = 1.75 + (i // 3) * 2.25
        add_rect(slide, x, y, 3.82, 2.0, fill=CARD, line=BORDER, radius=0.1)
        add_rect(slide, x + 0.25, y + 0.28, 0.1, 0.55, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, x + 0.48, y + 0.25, 3.1, 0.6, title, size=12.5, color=TEXT, bold=True,
                 line_spacing=1.0)
        add_text(slide, x + 0.25, y + 1.0, 3.35, 0.85, desc, size=10.2, color=MUTED,
                 line_spacing=1.08)

    add_text(slide, 0.72, 6.55, 11.9, 0.3,
             "El índice es una herramienta de priorización, no una medida normativa de equidad.",
             size=10.5, color=AMBER, bold=True)
    set_notes(slide, "Es importante declarar los límites: el GTFS es estático, la distancia es en "
                     "línea recta y el índice prioriza, no sentencia. Estas limitaciones no invalidan "
                     "los hallazgos, pero acotan su interpretación.")
    return slide


# ---------------------------------------------------------------------------
# 20 · Conclusiones
# ---------------------------------------------------------------------------
def slide_conclusiones(prs):
    slide = content_slide(prs, "19 · Conclusiones", "Lo que aprendimos")
    items = [
        ("El borde urbano concentra la desconexión.", "Paine, Lo Barnechea, Colina y comunas rurales lideran el índice.", RED),
        ("Densidad no es diversidad.", "La correlación densidad–rutas es solo r ≈ 0,46; la posición en la red importa.", AMBER),
        ("Hay alta redundancia de corredores.", "Las 5 comunidades principales agrupan el 84 % de las rutas: frecuencia y vulnerabilidad.", VIOLET),
        ("Quilicura y Puente Alto son críticos.", "Nodos centrales a 6,6–7,3 km de un hospital: prioridad para acceso a salud.", GREEN),
        ("La red es estable en tamaño.", "Los cambios se localizan en rutas y paradas del centro, no en una reorganización masiva.", CYAN),
    ]
    y = 1.72
    for i, (lead, desc, color) in enumerate(items, start=1):
        add_rect(slide, 0.72, y, 0.5, 0.5, fill=CARD2, line=BORDER, radius=0.2)
        add_text(slide, 0.72, y + 0.08, 0.5, 0.32, str(i), size=12, color=color, bold=True,
                 align=PP_ALIGN.CENTER)
        add_text(slide, 1.38, y - 0.03, 6.2, 0.32, lead, size=12.8, color=TEXT, bold=True)
        add_text(slide, 1.38, y + 0.31, 6.2, 0.3, desc, size=9.8, color=MUTED)
        y += 0.82

    add_rect(slide, 7.9, 1.72, 4.7, 4.15, fill=blend(BG, GREEN, 0.06), line=BORDER, radius=0.1)
    add_text(slide, 8.15, 1.9, 4.2, 0.3, "MENSAJE FINAL", size=10.5, color=GREEN, bold=True)
    add_text(slide, 8.15, 2.3, 4.2, 3.3,
             "El tablero no reemplaza la decisión pública: la hace visible y priorizable.\n\n"
             "Permite pasar de “falta cobertura” a “estas celdas y estos paraderos primero”.",
             size=14, color=TEXT, line_spacing=1.22)
    set_notes(slide, "Cinco conclusiones: borde desconectado, densidad no es diversidad, alta "
                     "redundancia, nodos críticos en Quilicura y Puente Alto, y una red estable. "
                     "El tablero convierte esos hallazgos en prioridades concretas.")
    return slide


# ---------------------------------------------------------------------------
# 21 · Cierre
# ---------------------------------------------------------------------------
def slide_cierre(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_rect(slide, 8.9, -1.8, 5.8, 5.8, fill=blend(BG, CYAN, 0.05), shape=MSO_SHAPE.OVAL)
    add_rect(slide, 10.8, 3.6, 3.6, 3.6, fill=blend(BG, VIOLET, 0.06), shape=MSO_SHAPE.OVAL)

    nodes = [(9.7, 2.2, 0.18, CYAN), (10.7, 2.6, 0.12, MUTED),
             (10.0, 3.3, 0.26, CYAN), (11.2, 3.4, 0.16, GREEN),
             (10.4, 4.2, 0.14, VIOLET), (11.5, 4.4, 0.2, PINK)]
    edges = [(0, 1), (0, 2), (1, 2), (2, 3), (2, 4), (3, 4), (3, 5), (4, 5)]
    for a, b in edges:
        _connector(slide, nodes[a][0] + nodes[a][2] / 2, nodes[a][1] + nodes[a][2] / 2,
                   nodes[b][0] + nodes[b][2] / 2, nodes[b][1] + nodes[b][2] / 2,
                   color=blend(BORDER, BG, 0.2), width=1.2)
    for x, y, d, color in nodes:
        add_rect(slide, x, y, d, d, fill=color, shape=MSO_SHAPE.OVAL)

    add_text(slide, 0.9, 1.55, 8.0, 1.2, "Gracias", size=64, color=TEXT, bold=True)
    add_text(slide, 0.9, 2.9, 8.0, 0.5, "¿Preguntas?", size=24, color=CYAN, bold=True)

    add_text(slide, 0.9, 4.15, 8.0, 0.3, "REPOSITORIO", size=10, color=MUTED, bold=True)
    add_text(slide, 0.9, 4.45, 8.4, 0.4,
             "github.com/BenjaminT-byte/pmd-santiago-en-red",
             size=15, color=TEXT, bold=True, font="Consolas")
    add_text(slide, 0.9, 5.2, 8.0, 0.3, "DASHBOARD", size=10, color=MUTED, bold=True)
    add_text(slide, 0.9, 5.5, 8.0, 0.4, "http://localhost:8000", size=15, color=TEXT,
             bold=True, font="Consolas")

    add_text(slide, 0.9, 6.45, 8.0, 0.3,
             "Diego Peña  ·  Benjamín Felipe Tello Valdivia  ·  PMD 2026",
             size=10.5, color=MUTED)
    set_notes(slide, "Eso es Santiago en Red. El dashboard y el repositorio quedan disponibles. "
                     "Quedo atento a preguntas.")
    return slide
