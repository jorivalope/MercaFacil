"""
Exportación a Excel con formato profesional (encabezado con el nombre del negocio,
columnas con formato de pesos, filtros y paneles inmovilizados).
"""
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from mercafacil.config import NOMBRE_NEGOCIO, NIT, carpeta_exportes

FORMATO_PESOS = '"$" #,##0'
FORMATO_PORCENTAJE = "0.0%"
FORMATO_NUMERO = "#,##0.##"

# Tipos de columna que se aceptan en "formatos"
PESOS, PORCENTAJE, NUMERO, TEXTO = "pesos", "porcentaje", "numero", "texto"


def nombre_archivo(prefijo: str, extension: str) -> Path:
    """Nombre único con fecha y hora, para no sobrescribir un archivo abierto en Excel."""
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    return carpeta_exportes() / f"{prefijo}_{marca}.{extension}"


def exportar_tabla(prefijo: str, titulo: str, encabezados: list[str], filas: list[list],
                   formatos: list[str] | None = None, totales: dict[int, str] | None = None) -> Path:
    """
    Crea un archivo de Excel con una tabla.

    formatos: un tipo por columna (PESOS, PORCENTAJE, NUMERO o TEXTO).
    totales:  {índice_columna: "suma"} para agregar una fila de totales al final.
    """
    formatos = formatos or [TEXTO] * len(encabezados)
    libro = Workbook()
    hoja = libro.active
    hoja.title = titulo[:31]  # Excel no permite nombres de hoja de más de 31 caracteres

    verde = PatternFill("solid", fgColor="1E8E4E")
    borde = Border(bottom=Side(style="thin", color="D9E2DD"))

    hoja["A1"] = NOMBRE_NEGOCIO
    hoja["A1"].font = Font(size=16, bold=True, color="1E8E4E")
    hoja["A2"] = f"{titulo}  ·  NIT {NIT}  ·  Generado el {datetime.now():%d/%m/%Y %H:%M}"
    hoja["A2"].font = Font(size=10, italic=True, color="5F6B66")

    fila_enc = 4
    for col, texto in enumerate(encabezados, start=1):
        celda = hoja.cell(row=fila_enc, column=col, value=texto)
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = verde
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    hoja.row_dimensions[fila_enc].height = 22

    for i, fila in enumerate(filas, start=fila_enc + 1):
        for col, valor in enumerate(fila, start=1):
            celda = hoja.cell(row=i, column=col, value=valor)
            celda.border = borde
            tipo = formatos[col - 1] if col - 1 < len(formatos) else TEXTO
            if tipo == PESOS:
                celda.number_format = FORMATO_PESOS
            elif tipo == PORCENTAJE:
                celda.number_format = FORMATO_PORCENTAJE
            elif tipo == NUMERO:
                celda.number_format = FORMATO_NUMERO
        if i % 2 == 0:
            for col in range(1, len(encabezados) + 1):
                hoja.cell(row=i, column=col).fill = PatternFill("solid", fgColor="F3F6F4")

    ultima = fila_enc + len(filas)
    if totales and filas:
        fila_total = ultima + 1
        hoja.cell(row=fila_total, column=1, value="TOTAL").font = Font(bold=True)
        for col_idx, operacion in totales.items():
            letra = get_column_letter(col_idx + 1)
            funcion = "SUM" if operacion == "suma" else "AVERAGE"
            celda = hoja.cell(row=fila_total, column=col_idx + 1,
                              value=f"={funcion}({letra}{fila_enc + 1}:{letra}{ultima})")
            celda.font = Font(bold=True)
            celda.number_format = FORMATO_PESOS if formatos[col_idx] == PESOS else FORMATO_NUMERO

    # Ancho de columnas según el contenido más largo
    for col, texto in enumerate(encabezados, start=1):
        largo = max([len(str(texto))] + [len(str(f[col - 1])) for f in filas if col - 1 < len(f)])
        hoja.column_dimensions[get_column_letter(col)].width = min(max(12, largo + 4), 60)

    hoja.freeze_panes = hoja.cell(row=fila_enc + 1, column=1)
    if filas:
        hoja.auto_filter.ref = f"A{fila_enc}:{get_column_letter(len(encabezados))}{ultima}"

    ruta = nombre_archivo(prefijo, "xlsx")
    libro.save(ruta)
    return ruta
