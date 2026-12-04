"""Utilidades de diseño para la presentación de Santiago en Red."""

from __future__ import annotations

from PIL import Image
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---------------------------------------------------------------------------
# Paleta y tipografías
# ---------------------------------------------------------------------------
BG = "0B1220"
CARD = "141E30"
CARD2 = "1B2740"
DARK = "080D17"
BORDER = "2A3A55"
TEXT = "E6EDF7"
MUTED = "93A4BC"
CYAN = "22D3EE"
GREEN = "10B981"
LIME = "84CC16"
AMBER = "F59E0B"
ORANGE = "F97316"
RED = "EF4444"
VIOLET = "A78BFA"
PINK = "FB7185"

FONT = "Segoe UI"
FONT_MONO = "Consolas"

W, H = 13.333, 7.5


def rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color)


def blend(c1: str, c2: str, t: float) -> str:
    """Mezcla dos colores hex (t=0 -> c1, t=1 -> c2)."""
    a = tuple(int(c1[i : i + 2], 16) for i in (0, 2, 4))
    b = tuple(int(c2[i : i + 2], 16) for i in (0, 2, 4))
    out = tuple(round(x + (y - x) * t) for x, y in zip(a, b))
    return "".join(f"{v:02X}" for v in out)


# ---------------------------------------------------------------------------
# Formas
# ---------------------------------------------------------------------------
def add_rect(
    slide,
    x,
    y,
    w,
    h,
    fill=None,
    line=None,
    line_w=1.0,
    radius=None,
    shape=MSO_SHAPE.ROUNDED_RECTANGLE,
):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill:
        shp.fill.solid()
        shp.fill.fore_color.rgb = rgb(fill)
    else:
        shp.fill.background()
    if line:
        shp.line.color.rgb = rgb(line)
        shp.line.width = Pt(line_w)
    else:
        shp.line.fill.background()
    if radius is not None:
        try:
            shp.adjustments[0] = radius
        except (IndexError, ValueError):
            pass
    return shp


def add_bg(slide, color=BG):
    add_rect(slide, 0, 0, W, H, fill=color, shape=MSO_SHAPE.RECTANGLE)


def add_text(
    slide,
    x,
    y,
    w,
    h,
    text,
    size=16,
    color=TEXT,
    bold=False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    font=FONT,
    line_spacing=1.0,
    space_after=0,
    margins=(0.0, 0.0, 0.0, 0.0),
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = Inches(margins[0])
    tf.margin_right = Inches(margins[1])
    tf.margin_top = Inches(margins[2])
    tf.margin_bottom = Inches(margins[3])
    lines = text.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = line
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)
    return box


def add_bullets(
    slide,
    x,
    y,
    w,
    h,
    items,
    size=15,
    color=TEXT,
    marker="▸",
    marker_color=CYAN,
    gap=6,
    line_spacing=1.05,
    font=FONT,
):
    """Lista de viñetas. Cada item puede ser str o (str, nivel)."""
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    first = True
    for item in items:
        text, level = (item, 0) if isinstance(item, str) else item
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.line_spacing = line_spacing
        p.space_after = Pt(gap)
        if level:
            p.level = 1
        mark = "·" if level else marker
        r1 = p.add_run()
        r1.text = ("   " if level else "") + mark + "  "
        r1.font.name = font
        r1.font.size = Pt(size)
        r1.font.bold = True
        r1.font.color.rgb = rgb(marker_color)
        r2 = p.add_run()
        r2.text = text
        r2.font.name = font
        r2.font.size = Pt(size)
        r2.font.color.rgb = rgb(color)
    return box


def add_code(slide, x, y, w, h, lines, size=10.5, color="A5F3FC"):
    add_rect(slide, x, y, w, h, fill=DARK, line=BORDER, radius=0.08)
    box = slide.shapes.add_textbox(Inches(x + 0.16), Inches(y + 0.12), Inches(w - 0.3), Inches(h - 0.2))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = 1.1
        run = p.add_run()
        run.text = line
        run.font.name = FONT_MONO
        run.font.size = Pt(size)
        run.font.color.rgb = rgb(color)
    return box


def add_picture_fit(slide, path, x, y, w, h):
    with Image.open(path) as im:
        iw, ih = im.size
    aspect = iw / ih
    box_aspect = w / h
    if aspect >= box_aspect:
        pw = w
        ph = w / aspect
    else:
        ph = h
        pw = h * aspect
    px = x + (w - pw) / 2
    py = y + (h - ph) / 2
    return slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))


# ---------------------------------------------------------------------------
# Tablas
# ---------------------------------------------------------------------------
def _clear_cell_borders(cell) -> None:
    """Elimina los bordes heredados del tema en una celda de tabla."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        for el in tc_pr.findall(qn(tag)):
            tc_pr.remove(el)
        ln = tc_pr.makeelement(qn(tag), {"w": "0"})
        ln.append(ln.makeelement(qn("a:noFill"), {}))
        tc_pr.insert(0 if tag == "a:lnL" else 1 if tag == "a:lnR" else 2 if tag == "a:lnT" else 3, ln)


def add_table(
    slide,
    x,
    y,
    w,
    h,
    headers,
    rows,
    widths,
    aligns=None,
    font_size=11,
    header_size=10.5,
    header_color=CYAN,
    first_col_bold=False,
):
    shape = slide.shapes.add_table(
        len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h)
    )
    table = shape.table

    # Quitar el estilo por defecto y usar "No Style, No Grid" para controlar
    # por completo rellenos y bordes.
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    for el in tbl_pr.findall(qn("a:tableStyleId")):
        tbl_pr.remove(el)
    style_id = tbl_pr.makeelement(qn("a:tableStyleId"), {})
    style_id.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    tbl_pr.append(style_id)

    for i, cw in enumerate(widths):
        table.columns[i].width = Inches(cw)
    row_h = h / (len(rows) + 1)
    for r in range(len(rows) + 1):
        table.rows[r].height = Inches(row_h)

    aligns = aligns or [PP_ALIGN.LEFT] * len(headers)

    def write_cell(cell, text, size, color, bold, align):
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(CARD)
        cell.margin_left = Inches(0.1)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.02)
        cell.margin_bottom = Inches(0.02)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        run = p.add_run()
        run.text = str(text)
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.color.rgb = rgb(color)

    for c, head in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = rgb(CARD2)
        cell.margin_left = Inches(0.1)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.02)
        cell.margin_bottom = Inches(0.02)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = aligns[c]
        run = p.add_run()
        run.text = str(head)
        run.font.name = FONT
        run.font.size = Pt(header_size)
        run.font.bold = True
        run.font.color.rgb = rgb(header_color)

    for r, row in enumerate(rows, start=1):
        for c, value in enumerate(row):
            write_cell(
                table.cell(r, c),
                value,
                font_size,
                TEXT,
                first_col_bold and c == 0,
                aligns[c],
            )
    for r in range(len(rows) + 1):
        for c in range(len(headers)):
            _clear_cell_borders(table.cell(r, c))
    return table


# ---------------------------------------------------------------------------
# Plantillas de diapositiva
# ---------------------------------------------------------------------------
def content_slide(prs, kicker, title, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)

    # Detalle decorativo superior derecho
    add_rect(slide, 11.55, 0.42, 1.05, 0.06, fill=blend(BG, CYAN, 0.55), shape=MSO_SHAPE.RECTANGLE)

    add_text(slide, 0.72, 0.38, 8.0, 0.3, kicker.upper(), size=10.5, color=CYAN, bold=True)
    add_text(slide, 0.7, 0.66, 11.2, 0.62, title, size=28, color=TEXT, bold=True)
    add_rect(slide, 0.72, 1.24, 0.82, 0.055, fill=CYAN, shape=MSO_SHAPE.RECTANGLE)
    if subtitle:
        add_text(slide, 0.72, 1.38, 11.3, 0.4, subtitle, size=12.5, color=MUTED)

    page = len(prs.slides)
    add_rect(slide, 0.7, 7.02, 11.93, 0.012, fill=BORDER, shape=MSO_SHAPE.RECTANGLE)
    add_text(
        slide,
        0.7,
        7.1,
        9.0,
        0.25,
        "Santiago en Red  ·  Cobertura y conectividad de la Red Metropolitana de Movilidad",
        size=8.5,
        color=MUTED,
    )
    add_text(slide, 11.4, 7.08, 1.2, 0.25, f"{page:02d}", size=9, color=MUTED, align=PP_ALIGN.RIGHT)
    return slide


def kpi_card(slide, x, y, w, h, value, label, color=CYAN, sub=None):
    add_rect(slide, x, y, w, h, fill=CARD, line=BORDER, radius=0.12)
    add_text(slide, x + 0.22, y + 0.16, w - 0.4, 0.5, value, size=25, color=color, bold=True)
    add_text(slide, x + 0.22, y + 0.66, w - 0.4, 0.3, label, size=10.5, color=MUTED)
    if sub:
        add_text(slide, x + 0.22, y + h - 0.3, w - 0.4, 0.22, sub, size=9, color=blend(MUTED, BG, 0.15))


def chip(slide, x, y, text, color=CYAN, w=None):
    width = w if w is not None else max(0.75, 0.11 * len(text) + 0.42)
    add_rect(slide, x, y, width, 0.34, fill=CARD, line=BORDER, radius=0.35)
    add_text(
        slide,
        x,
        y + 0.03,
        width,
        0.28,
        text,
        size=9.5,
        color=color,
        bold=True,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    return width


def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text
