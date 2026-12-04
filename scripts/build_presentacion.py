"""Genera la presentación de Santiago en Red en formato PowerPoint.

Uso:
    python scripts/build_presentacion.py

Salida:
    docs/presentacion_santiago_en_red.pptx
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

from deck import slides_a, slides_b, slides_c

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "presentacion_santiago_en_red.pptx"
DASHBOARD = ROOT / "docs" / "dashboard.jpeg"


def main() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slides_b.DASHBOARD = DASHBOARD

    slides_a.slide_portada(prs)
    slides_a.slide_agenda(prs)
    slides_a.slide_problema(prs)
    slides_a.slide_objetivos(prs)
    slides_a.slide_datos(prs)
    slides_a.slide_arquitectura(prs)
    slides_a.slide_geo(prs)

    slides_b.slide_indice(prs)
    slides_b.slide_grafo(prs)
    slides_b.slide_dashboard(prs)
    slides_b.slide_panorama(prs)
    slides_b.slide_zonas(prs)
    slides_b.slide_densidad(prs)
    slides_b.slide_comunidades(prs)

    slides_c.slide_criticos(prs)
    slides_c.slide_comparacion(prs)
    slides_c.slide_bases(prs)
    slides_c.slide_repro(prs)
    slides_c.slide_limitaciones(prs)
    slides_c.slide_conclusiones(prs)
    slides_c.slide_cierre(prs)

    props = prs.core_properties
    props.title = "Santiago en Red · Cobertura y conectividad de la Red Metropolitana de Movilidad"
    props.subject = "Proyecto semestral de Procesamiento Masivo de Datos"
    props.author = "Diego Peña · Benjamín Felipe Tello Valdivia"
    props.keywords = "GTFS, PostGIS, Neo4j, Leaflet, transporte público, Santiago"
    props.comments = "Presentación generada con python-pptx a partir de los resultados del proyecto."

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    print(f"[PPT] {len(prs.slides)} diapositivas -> {OUT}")


if __name__ == "__main__":
    main()
