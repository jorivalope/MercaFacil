"""
Convierte docs/MANUAL.md en docs/Manual_de_usuario.pdf (con portada, logo y capturas).

Entiende un subconjunto de Markdown: títulos (#, ##), párrafos, listas (- y 1.),
imágenes ![texto](ruta), bloques de código ``` y **negrita** / `código`.

Ejecutar:  python herramientas/generar_manual.py
"""
import re
import sys
from pathlib import Path

from PIL import Image as ImagenPIL
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer)

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from mercafacil import config as cfg  # noqa: E402

ORIGEN = RAIZ / "docs" / "MANUAL.md"
DESTINO = RAIZ / "docs" / "Manual_de_usuario.pdf"
VERDE = colors.HexColor("#1E8E4E")
NARANJA = colors.HexColor("#E8790C")
ANCHO_UTIL = letter[0] - 40 * mm

base = getSampleStyleSheet()
E = {
    "h1": ParagraphStyle("h1", parent=base["Title"], textColor=VERDE, fontSize=28, leading=34),
    "h2": ParagraphStyle("h2", parent=base["Heading1"], textColor=VERDE, fontSize=17, spaceBefore=14, spaceAfter=6),
    "h3": ParagraphStyle("h3", parent=base["Heading2"], textColor=NARANJA, fontSize=13),
    "p": ParagraphStyle("p", parent=base["Normal"], fontSize=10.5, leading=15, spaceAfter=6),
    "pie": ParagraphStyle("pie", parent=base["Normal"], fontSize=9, textColor=colors.HexColor("#5F6B66"),
                          alignment=1),
    "code": ParagraphStyle("code", parent=base["Code"], fontSize=9.5, leading=13, backColor=colors.HexColor("#F3F6F4"),
                           borderPadding=8, leftIndent=8, spaceBefore=4, spaceAfter=10),
}


def en_linea(texto: str) -> str:
    texto = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    texto = re.sub(r"`(.+?)`", r"<font face='Courier' color='#17713E'>\1</font>", texto)
    return texto


def imagen(ruta_relativa: str, alt: str):
    ruta = (ORIGEN.parent / ruta_relativa).resolve()
    if not ruta.exists():
        return Paragraph(f"[Falta la imagen: {ruta_relativa}]", E["p"])
    with ImagenPIL.open(ruta) as im:
        ancho, alto = im.size
    w = ANCHO_UTIL
    h = w * alto / ancho
    return KeepTogether([Spacer(1, 4), Image(str(ruta), width=w, height=h),
                         Paragraph(f"<i>{en_linea(alt)}</i>", E["pie"]), Spacer(1, 8)])


def portada() -> list:
    logo = cfg.ruta_recurso("assets/logo.png")
    elementos = [Spacer(1, 50 * mm)]
    if logo.exists():
        elementos.append(Image(str(logo), width=45 * mm, height=45 * mm))
    elementos += [
        Spacer(1, 10 * mm),
        Paragraph(cfg.NOMBRE_NEGOCIO, ParagraphStyle("t", parent=E["h1"], alignment=1, fontSize=36)),
        Paragraph("Manual de usuario", ParagraphStyle("s", parent=E["h2"], alignment=1, fontSize=20)),
        Spacer(1, 6 * mm),
        Paragraph(f"Calculadora comercial para minimercados · versión {cfg.VERSION}", E["pie"]),
        Spacer(1, 40 * mm),
        Paragraph(f"{cfg.ASIGNATURA}<br/>{cfg.INSTITUCION}<br/><br/>" + "<br/>".join(cfg.INTEGRANTES) + f"<br/><br/>Docente: {cfg.DOCENTE}", E["pie"]),
        PageBreak(),
    ]
    return elementos


def convertir(md: str) -> list:
    historia = portada()
    lineas = md.splitlines()
    i = 0
    lista: list = []
    tipo_lista = None
    parrafo: list[str] = []

    def cerrar_parrafo():
        if parrafo:
            historia.append(Paragraph(en_linea(" ".join(parrafo)), E["p"]))
            parrafo.clear()

    def cerrar_lista():
        nonlocal lista, tipo_lista
        if lista:
            items = [ListItem(partes) for partes in lista]
            if tipo_lista == "num":
                historia.append(ListFlowable(items, bulletType="1", leftIndent=16, bulletFontSize=9,
                                             bulletColor=VERDE))
            else:
                historia.append(ListFlowable(items, bulletType="bullet", start="•", leftIndent=16,
                                             bulletFontSize=9, bulletColor=VERDE))
            historia.append(Spacer(1, 4))
        lista, tipo_lista = [], None

    while i < len(lineas):
        linea = lineas[i]
        texto = linea.strip()
        if texto.startswith("```"):
            cerrar_parrafo(); cerrar_lista()
            bloque = []
            i += 1
            while i < len(lineas) and not lineas[i].strip().startswith("```"):
                bloque.append(lineas[i])
                i += 1
            historia.append(Preformatted("\n".join(bloque), E["code"]))
        elif texto.startswith("# "):
            cerrar_parrafo(); cerrar_lista()        # el título va en la portada
        elif texto.startswith("## "):
            cerrar_parrafo(); cerrar_lista()
            historia.append(Paragraph(en_linea(texto[3:]), E["h2"]))
        elif texto.startswith("### "):
            cerrar_parrafo(); cerrar_lista()
            historia.append(Paragraph(en_linea(texto[4:]), E["h3"]))
        elif m := re.match(r"!\[(.*?)\]\((.*?)\)", texto):
            cerrar_parrafo(); cerrar_lista()
            historia.append(imagen(m.group(2), m.group(1)))
        elif linea.startswith("   - ") and lista:
            # sub-viñeta: se agrega al último elemento de la lista
            lista[-1].append(Paragraph("– " + en_linea(texto[2:]), ParagraphStyle("sub", parent=E["p"], leftIndent=12)))
        elif m := re.match(r"^(\d+)\. (.*)", texto):
            cerrar_parrafo()
            if tipo_lista != "num":
                cerrar_lista()
                tipo_lista = "num"
            lista.append([Paragraph(en_linea(m.group(2)), E["p"])])
        elif texto.startswith("- "):
            cerrar_parrafo()
            if tipo_lista != "vin":
                cerrar_lista()
                tipo_lista = "vin"
            lista.append([Paragraph(en_linea(texto[2:]), E["p"])])
        elif not texto:
            cerrar_parrafo()
            if i + 1 < len(lineas) and not re.match(r"^(\d+\. |- |   - )", lineas[i + 1].lstrip(" ") if lineas[i + 1].startswith("   ") else lineas[i + 1]):
                cerrar_lista()
        else:
            cerrar_lista()
            parrafo.append(texto)
        i += 1
    cerrar_parrafo()
    cerrar_lista()
    return historia


def pie_de_pagina(lienzo, doc):
    if doc.page == 1:
        return
    lienzo.saveState()
    lienzo.setFont("Helvetica", 8.5)
    lienzo.setFillColor(colors.HexColor("#5F6B66"))
    lienzo.drawString(20 * mm, 12 * mm, f"{cfg.NOMBRE_NEGOCIO} · Manual de usuario")
    lienzo.drawRightString(letter[0] - 20 * mm, 12 * mm, f"Página {doc.page}")
    lienzo.setStrokeColor(VERDE)
    lienzo.line(20 * mm, 16 * mm, letter[0] - 20 * mm, 16 * mm)
    lienzo.restoreState()


def main():
    doc = SimpleDocTemplate(str(DESTINO), pagesize=letter, leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=18 * mm, bottomMargin=22 * mm, title="Manual de usuario de MercaFácil",
                            author="Equipo MercaFácil")
    doc.build(convertir(ORIGEN.read_text(encoding="utf-8")), onFirstPage=pie_de_pagina, onLaterPages=pie_de_pagina)
    print("Manual generado en", DESTINO)


if __name__ == "__main__":
    main()
