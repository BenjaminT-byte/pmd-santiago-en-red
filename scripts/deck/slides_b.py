"""Diapositivas 8 a 14: índice, grafo, dashboard y resultados principales."""

from __future__ import annotations

from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

from .theme import (
    AMBER, BG, BORDER, CARD, CARD2, CYAN, DARK, GREEN, LIME, MUTED, ORANGE,
    PINK, RED, TEXT, VIOLET, add_bg, add_bullets, add_picture_fit, add_rect,
    add_table, add_text, blend, chip, content_slide, kpi_card, rgb, set_notes,
)

DASHBOARD = None  # se asigna desde build_presentacion


def _connector(slide, x1, y1, x2, y2, color=BORDER, width=1.0):
    c = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2)
    )
    c.line.color.rgb = rgb(color)
    c.line.width = Pt(width)
    return c


# ---------------------------------------------------------------------------
# 8 · Índice de desconexión
# ---------------------------------------------------------------------------
def slide_indice(prs):
    slide = content_slide(prs, "07 · Metodología", "Índice de desconexión 0–100",
                          "Seis componentes normalizados y ponderados por relevancia")
    comps = [
        ("Acceso a paraderos", 40, CYAN),
        ("Densidad de paraderos", 20, GREEN),
        ("Diversidad de rutas", 15, AMBER),
        ("Frecuencia", 10, VIOLET),
        ("Centralidad", 10, PINK),
        ("Acceso a hospitales", 5, ORANGE),
    ]
    x, y, w = 0.75, 2.0, 11.85
    add_text(slide, x, 1.7, 11.0, 0.3, "PESOS DEL ÍNDICE", size=10.5, color=CYAN, bold=True)
    for name, weight, color in comps:
        seg = w * weight / 100
        add_rect(slide, x, y, seg - 0.012, 0.78, fill=color, shape=MSO_SHAPE.RECTANGLE)
        if seg > 0.62:
            add_text(slide, x, y + 0.24, seg, 0.32, f"{weight}%", size=12.5, color=DARK,
                     bold=True, align=PP_ALIGN.CENTER)
        x += seg

    # Leyenda
    for i, (name, weight, color) in enumerate(comps):
        lx = 0.8 + (i % 3) * 3.92
        ly = 3.12 + (i // 3) * 0.5
        add_rect(slide, lx, ly + 0.05, 0.16, 0.16, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, lx + 0.28, ly, 2.5, 0.26, name, size=10.5, color=TEXT)
        add_text(slide, lx + 3.15, ly, 0.55, 0.26, f"{weight}%", size=10.5, color=color,
                 bold=True, align=PP_ALIGN.RIGHT)

    # Escala
    add_text(slide, 0.78, 4.35, 5.9, 0.3, "LECTURA DEL ÍNDICE", size=10.5, color=CYAN, bold=True)
    scale = [GREEN, LIME, AMBER, ORANGE, RED]
    for i, color in enumerate(scale):
        add_rect(slide, 0.78 + i * 1.18, 4.72, 1.18, 0.3, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, 0.78 + i * 1.18 - 0.15, 5.06, 0.6, 0.22, str(i * 20),
                 size=9, color=MUTED, align=PP_ALIGN.CENTER)
    add_text(slide, 6.18, 5.06, 0.5, 0.22, "100", size=9, color=MUTED, align=PP_ALIGN.RIGHT)
    add_text(slide, 0.78, 5.38, 5.9, 0.75,
             "Verde = no es prioridad.  Rojo = candidato a intervención.",
             size=12, color=TEXT, bold=True, line_spacing=1.1)

    # Clases de acceso
    add_rect(slide, 7.0, 4.3, 5.6, 2.15, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 7.25, 4.45, 5.1, 0.3, "CLASES DE ACCESO", size=10.5, color=CYAN, bold=True)
    clases = [("Cubierta", "≤ 400 m", GREEN), ("Cobertura media", "400 – 800 m", AMBER),
              ("Baja cobertura", "800 – 1.500 m", ORANGE), ("Sin cobertura", "> 1.500 m", RED)]
    for i, (name, rng, color) in enumerate(clases):
        cy = 4.82 + i * 0.38
        add_rect(slide, 7.25, cy + 0.04, 0.14, 0.14, fill=color, shape=MSO_SHAPE.OVAL)
        add_text(slide, 7.5, cy - 0.02, 2.6, 0.26, name, size=10.5, color=TEXT)
        add_text(slide, 10.2, cy - 0.02, 2.15, 0.26, rng, size=10.5, color=MUTED,
                 align=PP_ALIGN.RIGHT)
    set_notes(slide, "El índice resume seis dimensiones. Acceso y densidad pesan 60%; el resto "
                     "captura diversidad, frecuencia, centralidad y salud. Es una herramienta de "
                     "priorización, no una medida normativa.")
    return slide


# ---------------------------------------------------------------------------
# 9 · Grafo
# ---------------------------------------------------------------------------
def slide_grafo(prs):
    slide = content_slide(prs, "08 · Metodología de grafos", "La red como grafo",
                          "Paraderos y rutas conectados por viajes y transbordos")
    rels = [
        ("NEXT", "Paradero → paradero dentro de un mismo viaje.", CYAN),
        ("STOPS_AT", "Ruta → paradero: qué recorridos usan cada parada.", GREEN),
        ("TRANSFER", "Paraderos a ≤ 300 m: transbordo peatonal.", VIOLET),
    ]
    for i, (name, desc, color) in enumerate(rels):
        y = 1.75 + i * 1.42
        add_rect(slide, 0.72, y, 5.95, 1.2, fill=CARD, line=BORDER, radius=0.1)
        add_rect(slide, 0.72, y, 0.08, 1.2, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, 0.98, y + 0.18, 1.7, 0.3, name, size=13.5, color=color, bold=True,
                 font="Consolas")
        add_text(slide, 0.98, y + 0.55, 5.4, 0.5, desc, size=11.5, color=TEXT, line_spacing=1.05)

    add_rect(slide, 6.95, 1.75, 5.65, 4.9, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 7.2, 1.9, 5.1, 0.3, "MÉTRICAS DE RED", size=10.5, color=CYAN, bold=True)
    metrics = [
        ("PageRank", "importancia de cada paradero dentro de la red"),
        ("Betweenness aproximado", "cuellos de botella · 120 muestras"),
        ("Louvain", "73 comunidades de paraderos · 18 de rutas"),
    ]
    for i, (name, desc) in enumerate(metrics):
        my = 2.3 + i * 0.78
        add_text(slide, 7.2, my, 5.1, 0.28, name, size=12.5, color=TEXT, bold=True)
        add_text(slide, 7.2, my + 0.28, 5.1, 0.24, desc, size=9.8, color=MUTED)

    # Mini grafo
    nodes = [
        (7.55, 5.05, 0.22, CYAN), (8.35, 4.75, 0.30, GREEN), (9.05, 5.3, 0.18, MUTED),
        (9.8, 4.85, 0.26, CYAN), (10.6, 5.35, 0.20, VIOLET), (11.35, 4.95, 0.30, PINK),
        (12.05, 5.55, 0.18, MUTED), (10.1, 5.85, 0.16, GREEN),
    ]
    edges = [(0, 1), (1, 2), (1, 3), (2, 3), (3, 4), (4, 5), (5, 6), (3, 7), (4, 7), (7, 5)]
    for a, b in edges:
        x1, y1 = nodes[a][0] + nodes[a][2] / 2, nodes[a][1] + nodes[a][2] / 2
        x2, y2 = nodes[b][0] + nodes[b][2] / 2, nodes[b][1] + nodes[b][2] / 2
        _connector(slide, x1, y1, x2, y2, color=blend(BORDER, BG, 0.2), width=1.2)
    for x, y, d, color in nodes:
        add_rect(slide, x, y, d, d, fill=color, shape=MSO_SHAPE.OVAL)
    add_text(slide, 7.2, 6.2, 5.1, 0.3, "Nodos = paraderos · aristas = viajes y transbordos",
             size=9, color=MUTED)
    set_notes(slide, "El grafo tiene paraderos y rutas. NEXT une paradas del mismo viaje, STOPS_AT "
                     "asocia rutas y TRANSFER conecta paradas cercanas. Sobre eso calculamos "
                     "centralidad y comunidades.")
    return slide


# ---------------------------------------------------------------------------
# 10 · Dashboard
# ---------------------------------------------------------------------------
def slide_dashboard(prs):
    slide = content_slide(prs, "09 · Producto", "El dashboard interactivo",
                          "Siete pestañas, capas conmutables y detalle por elemento")
    add_rect(slide, 0.72, 1.7, 8.25, 5.15, fill=CARD, line=BORDER, radius=0.08)
    if DASHBOARD is not None:
        add_picture_fit(slide, DASHBOARD, 0.82, 1.8, 8.05, 4.95)

    add_text(slide, 9.25, 1.72, 3.4, 0.3, "PESTAÑAS", size=10.5, color=CYAN, bold=True)
    tabs = ["Resumen", "Zonas", "Paraderos", "Comunas", "Rutas", "Comparación", "Método"]
    for i, tab in enumerate(tabs):
        ty = 2.08 + i * 0.36
        add_rect(slide, 9.25, ty, 0.3, 0.24, fill=CARD2, line=BORDER, radius=0.2)
        add_text(slide, 9.25, ty + 0.015, 0.3, 0.2, str(i + 1), size=8, color=CYAN,
                 bold=True, align=PP_ALIGN.CENTER)
        add_text(slide, 9.65, ty - 0.02, 2.8, 0.26, tab, size=10.5, color=TEXT)

    add_rect(slide, 9.25, 4.72, 3.35, 2.05, fill=blend(BG, CYAN, 0.05), line=BORDER, radius=0.1)
    add_text(slide, 9.45, 4.86, 3.0, 0.28, "CÓMO SE USA", size=9.5, color=CYAN, bold=True)
    add_bullets(slide, 9.45, 5.18, 3.0, 1.5, [
        "Filtra por score, comuna o ruta.",
        "Haz clic para ver el detalle.",
        "Activa capas y compara feeds.",
    ], size=9.8, gap=4, marker_color=GREEN)
    set_notes(slide, "El tablero tiene siete pestañas. La capa principal es la grilla de zonas; "
                     "también se pueden ver paraderos, comunas, rutas y la comparación de feeds.")
    return slide


# ---------------------------------------------------------------------------
# 11 · Panorama de la red
# ---------------------------------------------------------------------------
def slide_panorama(prs):
    slide = content_slide(prs, "10 · Resultados", "Panorama de la red",
                          "Una red densa en el centro y muy extensa en la periferia")
    kpis = [
        ("12.497", "paraderos", CYAN), ("425", "rutas", GREEN),
        ("10.609", "viajes/día", AMBER), ("6.213", "celdas de 500 m", VIOLET),
    ]
    for i, (value, label, color) in enumerate(kpis):
        kpi_card(slide, 0.72 + i * 3.02, 1.65, 2.84, 1.05, value, label, color=color)

    # Histograma
    add_text(slide, 0.75, 2.92, 7.5, 0.3, "DISTRIBUCIÓN DEL ÍNDICE (N.º DE CELDAS)",
             size=10, color=CYAN, bold=True)
    data = [281, 406, 539, 519, 533, 42, 391, 671, 493, 2338]
    colors = [GREEN, GREEN, LIME, LIME, AMBER, AMBER, ORANGE, ORANGE, RED, RED]
    x0, base, max_h = 0.85, 6.28, 2.35
    slot = 7.35 / len(data)
    bar_w = 0.48
    for i, (v, color) in enumerate(zip(data, colors)):
        bx = x0 + i * slot + (slot - bar_w) / 2
        bh = max(0.03, max_h * v / max(data))
        add_rect(slide, bx, base - bh, bar_w, bh, fill=color, shape=MSO_SHAPE.RECTANGLE)
        add_text(slide, bx - 0.12, base - bh - 0.24, bar_w + 0.24, 0.2, str(v),
                 size=7.5, color=TEXT, align=PP_ALIGN.CENTER)
        if i % 2 == 0:
            add_text(slide, bx - 0.15, base + 0.05, bar_w + 0.3, 0.2, f"{i*10}",
                     size=7.5, color=MUTED, align=PP_ALIGN.CENTER)
    add_rect(slide, 0.85, base, 7.35, 0.015, fill=BORDER, shape=MSO_SHAPE.RECTANGLE)
    add_text(slide, 8.0, base + 0.05, 0.4, 0.2, "100", size=7.5, color=MUTED,
             align=PP_ALIGN.CENTER)

    # Insight
    add_rect(slide, 8.55, 3.05, 4.05, 3.55, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 8.8, 3.2, 3.6, 0.3, "LECTURA", size=10.5, color=CYAN, bold=True)
    add_bullets(slide, 8.8, 3.55, 3.55, 2.9, [
        "Distribución bimodal: centro conectado y periferia extensa.",
        "2.338 celdas (38 %) tienen score ≥ 90.",
        "Solo 281 celdas están entre 0 y 10.",
        "Score medio: 66,8.",
    ], size=11, gap=7)
    set_notes(slide, "La distribución es bimodal. Hay un grupo pequeño de celdas muy conectadas y "
                     "una masa enorme de celdas con score alto, sobre todo en el borde urbano.")
    return slide


# ---------------------------------------------------------------------------
# 12 · Zonas desconectadas
# ---------------------------------------------------------------------------
def slide_zonas(prs):
    slide = content_slide(prs, "11 · Resultados", "Zonas más desconectadas",
                          "El borde urbano y las comunas rurales concentran la brecha")
    headers = ["Comuna", "Índice", "Sin 400 m", "Celdas"]
    rows = [
        ["San José de Maipo", "100,0", "100 %", "8"],
        ["Peñaflor", "100,0", "100 %", "33"],
        ["Paine", "97,8", "99,2 %", "358"],
        ["Calera de Tango", "97,0", "98,3 %", "175"],
        ["Buin", "93,7", "97,2 %", "424"],
        ["Colina", "92,0", "89,0 %", "146"],
        ["Pirque", "90,5", "90,2 %", "306"],
        ["Lampa", "90,1", "87,6 %", "250"],
        ["Padre Hurtado", "85,1", "82,2 %", "152"],
        ["Lo Barnechea", "77,0", "67,9 %", "274"],
    ]
    add_table(slide, 0.72, 1.72, 6.45, 4.75, headers, rows,
              [2.45, 1.05, 1.15, 1.0],
              aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
              font_size=10.5, header_size=10, first_col_bold=True)

    stats = [
        ("19 / 40", "de las celdas del top 40 están en Lo Barnechea", RED),
        ("16 / 40", "están en Paine", ORANGE),
        ("5 / 40", "están en Colina", AMBER),
    ]
    for i, (value, label, color) in enumerate(stats):
        y = 1.75 + i * 1.18
        add_rect(slide, 7.55, y, 5.05, 1.0, fill=CARD, line=BORDER, radius=0.1)
        add_text(slide, 7.78, y + 0.12, 1.6, 0.5, value, size=22, color=color, bold=True)
        add_text(slide, 9.35, y + 0.18, 3.0, 0.65, label, size=10.5, color=TEXT, line_spacing=1.05)

    add_rect(slide, 7.55, 5.28, 5.05, 1.18, fill=blend(BG, RED, 0.06), line=BORDER, radius=0.1)
    add_text(slide, 7.8, 5.42, 4.6, 0.9,
             "Son zonas de expansión urbana o rurales: la grilla captura grandes paños "
             "sin paraderos. San José de Maipo y Peñaflor no tienen paradas propias.",
             size=10.2, color=MUTED, line_spacing=1.08)
    set_notes(slide, "El top de zonas está dominado por Paine, Lo Barnechea y Colina. Son áreas "
                     "extensas, de baja densidad, donde la caminata a un paradero supera los 2-3 km.")
    return slide


# ---------------------------------------------------------------------------
# 13 · Densidad vs rutas
# ---------------------------------------------------------------------------
def slide_densidad(prs):
    slide = content_slide(prs, "12 · Resultados", "Densidad no es diversidad",
                          "Tener más paraderos por km² no garantiza más rutas")
    headers = ["Comuna", "Parad./km²", "Paraderos", "Rutas"]
    rows = [
        ["San Ramón", "41,0", "206", "44"],
        ["Santiago", "30,8", "633", "141"],
        ["Lo Prado", "29,4", "183", "44"],
        ["Independencia", "29,1", "143", "30"],
        ["Conchalí", "27,9", "261", "41"],
        ["La Cisterna", "27,7", "274", "54"],
        ["Providencia", "27,0", "307", "80"],
        ["Cerro Navia", "26,2", "244", "35"],
    ]
    add_table(slide, 0.72, 1.72, 4.95, 3.95, headers, rows,
              [1.75, 1.1, 1.05, 0.8],
              aligns=[PP_ALIGN.LEFT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
              font_size=10.5, header_size=10, first_col_bold=True)

    cards = [
        ("r ≈ 0,46", "densidad ↔ rutas", "Correlación moderada", AMBER),
        ("r ≈ 0,78", "paraderos ↔ rutas", "Correlación fuerte", GREEN),
    ]
    for i, (value, label, desc, color) in enumerate(cards):
        x = 5.95 + i * 3.35
        add_rect(slide, x, 1.72, 3.15, 1.65, fill=CARD, line=BORDER, radius=0.1)
        add_text(slide, x + 0.22, 1.88, 2.7, 0.45, value, size=21, color=color, bold=True)
        add_text(slide, x + 0.22, 2.34, 2.7, 0.25, label, size=9.5, color=MUTED)
        add_text(slide, x + 0.22, 2.64, 2.7, 0.55, desc, size=10.5, color=TEXT)

    add_rect(slide, 5.95, 3.7, 6.5, 2.78, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 6.2, 3.86, 6.0, 0.3, "INTERPRETACIÓN", size=10.5, color=CYAN, bold=True)
    add_bullets(slide, 6.2, 4.2, 6.0, 2.1, [
        "La densidad explica solo una parte de la oferta de rutas.",
        "Santiago, Providencia y Estación Central tienen muchas rutas por paradero.",
        "La posición en la red y los corredores importan tanto como la cantidad de paradas.",
        "Comunas periféricas pueden tener alta densidad y baja diversidad relativa.",
    ], size=11.5, gap=6)
    set_notes(slide, "La correlación entre densidad y rutas es moderada, 0,46. En cambio, el número "
                     "de paraderos y de rutas se correlaciona fuerte, 0,78. La oferta depende de la "
                     "posición en la red, no solo de cuántas paradas hay.")
    return slide


# ---------------------------------------------------------------------------
# 14 · Comunidades de rutas
# ---------------------------------------------------------------------------
def slide_comunidades(prs):
    slide = content_slide(prs, "13 · Resultados", "Comunidades y redundancia",
                          "Louvain agrupa rutas que comparten paraderos")
    headers = ["Com.", "Rutas", "Paraderos", "Viajes/día"]
    rows = [
        ["1", "79", "3.422", "1.287"],
        ["2", "78", "2.915", "1.177"],
        ["3", "72", "2.703", "1.259"],
        ["4", "71", "2.453", "1.073"],
        ["5", "55", "2.267", "873"],
        ["8", "2", "28", "58"],
    ]
    add_table(slide, 0.72, 1.72, 4.55, 3.6, headers, rows,
              [0.8, 0.9, 1.25, 1.2],
              aligns=[PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
              font_size=11, header_size=10)

    add_rect(slide, 5.65, 1.72, 6.85, 2.05, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 5.9, 1.88, 6.3, 0.3, "LECTURA", size=10.5, color=CYAN, bold=True)
    add_text(slide, 5.9, 2.2, 6.3, 1.4,
             "Las cinco comunidades principales agrupan el 84 % de las rutas. "
             "Hay alta redundancia de corredores: buena frecuencia, pero también "
             "vulnerabilidad si un corredor se interrumpe.",
             size=12.5, color=TEXT, line_spacing=1.12)

    add_rect(slide, 5.65, 3.95, 6.85, 2.55, fill=CARD, line=BORDER, radius=0.1)
    add_text(slide, 5.9, 4.1, 6.3, 0.3, "PARES QUE MÁS PARADEROS COMPARTEN", size=10, color=CYAN,
             bold=True)
    pares = [("302 / 302n", "138 paraderos", "Jaccard 0,93"),
             ("204 / 204n", "141 paraderos", "Jaccard 0,83"),
             ("406 / 426", "158 paraderos", "Jaccard 0,79"),
             ("I10 / I10n", "134 paraderos", "Jaccard 0,78")]
    for i, (pair, shared, jac) in enumerate(pares):
        py = 4.48 + i * 0.47
        add_text(slide, 5.9, py, 2.1, 0.26, pair, size=11, color=TEXT, bold=True,
                 font="Consolas")
        add_text(slide, 7.95, py, 2.2, 0.26, shared, size=10.5, color=MUTED)
        add_text(slide, 10.25, py, 2.0, 0.26, jac, size=10.5, color=GREEN,
                 align=PP_ALIGN.RIGHT)
    set_notes(slide, "Detectamos 18 comunidades de rutas. Las cinco mayores concentran el 84% de "
                     "los recorridos. Eso da frecuencia, pero también significa que un corte de "
                     "corredor afecta a muchas rutas a la vez.")
    return slide
