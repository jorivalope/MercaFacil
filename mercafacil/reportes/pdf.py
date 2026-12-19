"""
Documentos PDF: cotización para el cliente, recibo de venta (tirilla) y reporte de cálculo.
"""
from datetime import datetime, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from mercafacil.config import (DIRECCION, IVA, NIT, NOMBRE_NEGOCIO, TELEFONO, ESLOGAN, ruta_recurso)
from mercafacil.logica.formato import cantidad, pesos, porcentaje
from mercafacil.reportes.excel import nombre_archivo

VERDE = colors.HexColor("#1E8E4E")
VERDE_CLARO = colors.HexColor("#E8F5EE")
NARANJA = colors.HexColor("#E8790C")
GRIS = colors.HexColor("#5F6B66")

_estilos = getSampleStyleSheet()
TITULO = ParagraphStyle("titulo", parent=_estilos["Title"], textColor=VERDE, fontSize=20, alignment=0,
                        spaceAfter=2)
NORMAL = ParagraphStyle("normal", parent=_estilos["Normal"], fontSize=10, leading=13)
PEQUENO = ParagraphStyle("pequeno", parent=NORMAL, fontSize=8.5, textColor=GRIS, leading=11)
DERECHA = ParagraphStyle("derecha", parent=NORMAL, alignment=2)


def _escapar(texto) -> str:
    """Evita que caracteres como < o & del usuario rompan el PDF."""
    return str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _encabezado(titulo_documento: str, numero: str = "") -> list:
    logo = ruta_recurso("assets/logo.png")
    imagen = Image(str(logo), width=22 * mm, height=22 * mm) if logo.exists() else Spacer(22 * mm, 22 * mm)
    datos_negocio = Paragraph(
        f"<b><font size=18 color='#1E8E4E'>{NOMBRE_NEGOCIO}</font></b><br/>"
        f"<font color='#5F6B66'>{ESLOGAN}<br/>NIT {NIT} · {DIRECCION} · Tel. {TELEFONO}</font>",
        NORMAL,
    )
    documento = Paragraph(
        f"<b><font size=13 color='#E8790C'>{titulo_documento}</font></b><br/>"
        f"{numero}<br/><font color='#5F6B66'>{datetime.now():%d/%m/%Y %I:%M %p}</font>",
        DERECHA,
    )
    tabla = Table([[imagen, datos_negocio, documento]], colWidths=[26 * mm, 100 * mm, 60 * mm])
    tabla.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, 0), 2, VERDE),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    return [tabla, Spacer(1, 6 * mm)]


def _tabla_items(items) -> Table:
    datos = [["#", "Descripción", "Cant.", "Valor unitario", "Total"]]
    for n, item in enumerate(items, start=1):
        datos.append([
            str(n), Paragraph(_escapar(item["nombre"]), NORMAL), cantidad(item["cantidad"]),
            pesos(item["precio"]), pesos(item["cantidad"] * item["precio"]),
        ])
    tabla = Table(datos, colWidths=[10 * mm, 86 * mm, 18 * mm, 36 * mm, 36 * mm], repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VERDE),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, VERDE_CLARO]),
        ("LINEBELOW", (0, -1), (-1, -1), 0.8, VERDE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tabla


def _tabla_totales(filas: list[tuple[str, str]]) -> Table:
    tabla = Table(filas, colWidths=[50 * mm, 36 * mm], hAlign="RIGHT")
    tabla.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("TEXTCOLOR", (0, -1), (-1, -1), VERDE),
        ("LINEABOVE", (0, -1), (-1, -1), 1, VERDE),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    return tabla


def pdf_cotizacion(cot, items):
    """cot: fila de la tabla cotizaciones; items: filas de detalle_cotizacion."""
    ruta = nombre_archivo(f"Cotizacion_{cot['id']:05d}", "pdf")
    doc = SimpleDocTemplate(str(ruta), pagesize=letter, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm,
                            title=f"Cotización {cot['id']:05d}", author=NOMBRE_NEGOCIO)
    fecha = datetime.strptime(cot["fecha"], "%Y-%m-%d %H:%M:%S")
    vence = fecha + timedelta(days=cot["validez_dias"])

    historia = _encabezado("COTIZACIÓN", f"N.º {cot['id']:05d}")
    cliente = [
        [Paragraph("<b>Cliente:</b> " + _escapar(cot["cliente"]), NORMAL),
         Paragraph("<b>Fecha:</b> " + fecha.strftime("%d/%m/%Y"), NORMAL)],
        [Paragraph("<b>CC/NIT:</b> " + _escapar(cot["documento"] or "—"), NORMAL),
         Paragraph("<b>Válida hasta:</b> " + vence.strftime("%d/%m/%Y"), NORMAL)],
        [Paragraph("<b>Teléfono:</b> " + _escapar(cot["telefono"] or "—"), NORMAL), ""],
    ]
    t = Table(cliente, colWidths=[110 * mm, 76 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D9E2DD")),
                           ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FAFCFB")),
                           ("TOPPADDING", (0, 0), (-1, -1), 4)]))
    historia += [t, Spacer(1, 6 * mm), _tabla_items(items), Spacer(1, 4 * mm)]

    filas = [("Subtotal:", pesos(cot["subtotal"]))]
    if cot["descuento"]:
        filas.append((f"Descuento ({porcentaje(cot['descuento_pct'], 0)}):", "-" + pesos(cot["descuento"])))
    filas += [
        ("Base sin IVA:", pesos(cot["base"])),
        (f"IVA ({porcentaje(IVA, 0)}):", pesos(cot["iva"])),
        ("TOTAL A PAGAR:", pesos(cot["total"])),
    ]
    historia += [_tabla_totales(filas), Spacer(1, 10 * mm)]
    historia.append(Paragraph(
        "Los precios incluyen IVA. Esta cotización no es una factura y los precios pueden variar "
        "después de la fecha de validez. ¡Gracias por preferirnos!", PEQUENO))
    doc.build(historia)
    return ruta


def pdf_recibo(venta, detalle):
    """Recibo tipo tirilla (80 mm de ancho), como el de una caja registradora."""
    ruta = nombre_archivo(f"Recibo_{venta['id']:06d}", "pdf")
    alto = (115 + 9 * len(detalle)) * mm
    doc = SimpleDocTemplate(str(ruta), pagesize=(80 * mm, alto), leftMargin=5 * mm, rightMargin=5 * mm,
                            topMargin=5 * mm, bottomMargin=5 * mm, title=f"Recibo {venta['id']}")
    centro = ParagraphStyle("c", parent=NORMAL, alignment=1, fontSize=9, leading=11)
    historia = []
    logo = ruta_recurso("assets/logo.png")
    if logo.exists():
        historia.append(Image(str(logo), width=14 * mm, height=14 * mm))
    historia += [
        Paragraph(f"<b><font size=13>{NOMBRE_NEGOCIO}</font></b>", centro),
        Paragraph(f"NIT {NIT}<br/>{DIRECCION}<br/>Tel. {TELEFONO}", centro),
        Spacer(1, 3 * mm),
        Paragraph(f"<b>Recibo de venta N.º {venta['id']:06d}</b><br/>{venta['fecha']}", centro),
        Spacer(1, 3 * mm),
    ]
    datos = [["Producto", "Cant", "Total"]]
    for d in detalle:
        datos.append([Paragraph(_escapar(d["nombre"]), ParagraphStyle("p", fontSize=8, leading=9)),
                      cantidad(d["cantidad"]), pesos(d["cantidad"] * d["precio"])])
    t = Table(datos, colWidths=[38 * mm, 10 * mm, 22 * mm])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 8), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.black), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    historia.append(t)
    filas = [("Subtotal", pesos(venta["subtotal"]))]
    if venta["descuento"]:
        filas.append(("Descuento", "-" + pesos(venta["descuento"])))
    filas += [("Base", pesos(venta["base"])), (f"IVA {porcentaje(IVA, 0)}", pesos(venta["iva"])),
              ("TOTAL", pesos(venta["total"])), (f"Pago ({venta['metodo_pago']})", pesos(venta["recibido"])),
              ("Cambio", pesos(venta["cambio"]))]
    tt = Table(filas, colWidths=[40 * mm, 30 * mm])
    tt.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 8.5), ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                            ("FONTNAME", (0, -3), (-1, -3), "Helvetica-Bold"),
                            ("FONTSIZE", (0, -3), (-1, -3), 11)]))
    historia += [Spacer(1, 2 * mm), tt, Spacer(1, 4 * mm),
                 Paragraph("¡Gracias por su compra!<br/>Vuelva pronto", centro)]
    doc.build(historia)
    return ruta


def pdf_reporte(titulo: str, subtitulo: str, filas: list[tuple[str, str]], notas: list[str] | None = None):
    """Reporte genérico de un cálculo (precio, indicador, fórmula) para imprimir o guardar."""
    ruta = nombre_archivo(titulo.replace(" ", "_")[:40], "pdf")
    doc = SimpleDocTemplate(str(ruta), pagesize=letter, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm, title=titulo, author=NOMBRE_NEGOCIO)
    historia = _encabezado(titulo.upper())
    if subtitulo:
        historia += [Paragraph(_escapar(subtitulo), NORMAL), Spacer(1, 4 * mm)]
    datos = [[Paragraph(_escapar(k), NORMAL), Paragraph(f"<b>{_escapar(v)}</b>", DERECHA)] for k, v in filas]
    t = Table(datos, colWidths=[120 * mm, 66 * mm])
    t.setStyle(TableStyle([
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, VERDE_CLARO]),
        ("LINEBELOW", (0, -1), (-1, -1), 1, VERDE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    historia.append(t)
    for nota in notas or []:
        historia += [Spacer(1, 3 * mm), Paragraph("• " + _escapar(nota), PEQUENO)]
    doc.build(historia)
    return ruta
