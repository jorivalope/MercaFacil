"""
Configuración general del programa: datos del negocio, colores, impuestos y rutas.

Todo lo que se podría querer cambiar sin tocar la lógica está aquí, en un solo lugar.
"""
import os
import sys
from pathlib import Path

# ----------------------------------------------------------------------------
# Datos del negocio (aparecen en la ventana, en los PDF y en los Excel)
# ----------------------------------------------------------------------------
NOMBRE_NEGOCIO = "MercaFácil"
ESLOGAN = "Tu minimercado de barrio"
NIT = "900.123.456-7"          # NIT de ejemplo
DIRECCION = "Calle 10 # 5-23, Barrio Centro"
CIUDAD = "Colombia"
TELEFONO = "300 123 4567"
VERSION = "1.1.0"

# Integrantes del grupo: reemplazar los espacios por los nombres reales.
INTEGRANTES = [
    "Deisy Juliana Penagos Zapata",
    "Jorge Iván Lozano Peláez",
]
INSTITUCION = "TecMD - Fundación Politécnico Minuto de Dios"
ASIGNATURA = "Paradigmas y lenguajes de programación"
DOCENTE = "José Luis Rodriguez Cortes"

# ----------------------------------------------------------------------------
# Impuestos y reglas del negocio (Colombia)
# ----------------------------------------------------------------------------
IVA = 0.19                      # 19 % - tarifa general del IVA en Colombia
MONEDA = "COP"
VALOR_MAXIMO = 1_000_000_000_000  # Un billón: tope para evitar números absurdos
DIAS_VALIDEZ_COTIZACION = 15

# ----------------------------------------------------------------------------
# Paleta de colores. Cada color es una pareja (modo claro, modo oscuro).
# ----------------------------------------------------------------------------
VERDE = ("#1E8E4E", "#2DBE6C")
VERDE_HOVER = ("#17713E", "#25A35C")
NARANJA = ("#E8790C", "#F59A3C")
NARANJA_HOVER = ("#C76505", "#DB8226")
ROJO = ("#C8372D", "#EF5B50")
ROJO_HOVER = ("#A52B23", "#D4473D")
AZUL = ("#1F6FB2", "#4EA3E8")
GRIS_TEXTO = ("#5F6B66", "#A3B0AA")
FONDO = ("#F3F6F4", "#141917")
FONDO_PANEL = ("#FFFFFF", "#1E2522")
FONDO_LATERAL = ("#0F5132", "#0D1F17")
BORDE = ("#D9E2DD", "#2E3934")

FUENTE = "Segoe UI"


# ----------------------------------------------------------------------------
# Rutas
# ----------------------------------------------------------------------------
def esta_empaquetado() -> bool:
    """True cuando el programa corre como .exe generado por PyInstaller."""
    return getattr(sys, "frozen", False)


def ruta_recurso(relativa: str) -> Path:
    """
    Devuelve la ruta de un recurso (logo, gramática...).

    PyInstaller descomprime los recursos en una carpeta temporal (sys._MEIPASS),
    por eso la ruta cambia entre ejecutar el .py y ejecutar el .exe.
    """
    if esta_empaquetado():
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    else:
        base = Path(__file__).resolve().parent.parent
    return base / relativa


def carpeta_datos() -> Path:
    """Carpeta donde se guarda la base de datos y el registro de errores."""
    if esta_empaquetado():
        base = Path(os.environ.get("APPDATA", Path.home())) / "MercaFacil"
    else:
        base = Path(__file__).resolve().parent.parent / "datos_app"
    base.mkdir(parents=True, exist_ok=True)
    return base


def carpeta_exportes() -> Path:
    """Carpeta donde se guardan los Excel y PDF que genera el usuario."""
    documentos = Path.home() / "Documents"
    if not documentos.exists():
        documentos = Path.home()
    carpeta = documentos / "MercaFacil"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def carpeta_imagenes() -> Path:
    """Carpeta donde se guardan las fotos de productos que elige el usuario."""
    carpeta = carpeta_datos() / "imagenes"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


RUTA_BD = carpeta_datos() / "mercafacil.db"
RUTA_LOG = carpeta_datos() / "errores.log"
