"""
Validación de todo lo que escribe el usuario.

Regla de oro del proyecto: el programa NUNCA se cierra por un dato mal escrito.
Cada función de este módulo convierte el texto del usuario en un valor seguro,
o lanza ErrorValidacion con un mensaje claro en español que la interfaz muestra.
"""
import re

from mercafacil.config import VALOR_MAXIMO


class ErrorValidacion(ValueError):
    """Error causado por un dato incorrecto del usuario (no es un fallo del programa)."""


# Solo se aceptan dígitos, con un separador decimal opcional.
# Esto rechaza de una vez textos como "nan", "inf", "1e999" o "12abc",
# que la función float() de Python sí aceptaría.
_PATRON_NUMERO = re.compile(r"^-?\d+(\.\d+)?$", re.ASCII)
_MILES_PUNTO = re.compile(r"^-?\d{1,3}(\.\d{3})+$", re.ASCII)   # 1.500.000
_MILES_COMA = re.compile(r"^-?\d{1,3}(,\d{3})+$", re.ASCII)     # 1,500,000


def normalizar_numero(texto: str) -> str:
    """
    Convierte lo que escribe una persona en Colombia a un número que Python entienda.

    Ejemplos:
        "$ 1.500.000"  -> "1500000"    (punto como separador de miles)
        "2.500,75"     -> "2500.75"    (coma como decimal)
        "12,5"         -> "12.5"
        "12.5"         -> "12.5"
        "19%"          -> "19"
    """
    limpio = (texto or "").strip().replace("$", "").replace("%", "")
    limpio = limpio.replace(" ", "").replace(" ", "").replace("'", "")

    tiene_punto = "." in limpio
    tiene_coma = "," in limpio

    if tiene_punto and tiene_coma:
        # El separador que aparece de último es el decimal.
        if limpio.rfind(",") > limpio.rfind("."):
            limpio = limpio.replace(".", "").replace(",", ".")
        else:
            limpio = limpio.replace(",", "")
    elif tiene_punto and _MILES_PUNTO.match(limpio):
        limpio = limpio.replace(".", "")
    elif tiene_coma and _MILES_COMA.match(limpio):
        limpio = limpio.replace(",", "")
    elif tiene_coma:
        limpio = limpio.replace(",", ".")
    return limpio


def parsear_numero(
    texto: str,
    nombre: str = "El valor",
    minimo: float | None = 0,
    maximo: float = VALOR_MAXIMO,
    permitir_cero: bool = True,
    entero: bool = False,
    obligatorio: bool = True,
    por_defecto: float = 0,
) -> float:
    """
    Convierte texto en número y verifica que tenga sentido para el negocio.

    Lanza ErrorValidacion con un mensaje pensado para el usuario final.
    """
    if texto is None or str(texto).strip() == "":
        if obligatorio:
            raise ErrorValidacion(f"{nombre} es obligatorio. Escribe un número.")
        return por_defecto

    limpio = normalizar_numero(str(texto))
    if not _PATRON_NUMERO.match(limpio):
        raise ErrorValidacion(
            f"{nombre} debe ser un número. Escribiste «{str(texto).strip()[:20]}»."
        )

    valor = float(limpio)

    if entero and not valor.is_integer():
        raise ErrorValidacion(f"{nombre} debe ser un número entero, sin decimales.")
    if minimo is not None and valor < minimo:
        if minimo == 0:
            raise ErrorValidacion(f"{nombre} no puede ser negativo.")
        raise ErrorValidacion(f"{nombre} debe ser mayor o igual a {minimo:g}.")
    if not permitir_cero and valor == 0:
        raise ErrorValidacion(f"{nombre} no puede ser cero.")
    if valor > maximo:
        raise ErrorValidacion(f"{nombre} es demasiado grande (máximo {maximo:,.0f}).".replace(",", "."))
    return int(valor) if entero else valor


def parsear_porcentaje(
    texto: str,
    nombre: str = "El porcentaje",
    maximo: float = 100,
    permitir_cero: bool = True,
    permitir_maximo: bool = True,
    obligatorio: bool = True,
) -> float:
    """
    Lee un porcentaje escrito como "30", "30%" o "12,5" y lo devuelve como fracción (0.30).
    """
    valor = parsear_numero(
        texto, nombre, minimo=0, maximo=10_000, permitir_cero=permitir_cero,
        obligatorio=obligatorio, por_defecto=0,
    )
    if valor > maximo or (not permitir_maximo and valor == maximo):
        limite = "menor que" if not permitir_maximo else "como máximo"
        raise ErrorValidacion(f"{nombre} debe ser {limite} {maximo:g} %.")
    return valor / 100


def validar_texto(texto: str, nombre: str = "El campo", obligatorio: bool = True,
                  largo_maximo: int = 80) -> str:
    """Limpia un texto y verifica que no esté vacío ni sea exageradamente largo."""
    limpio = " ".join((texto or "").split())
    if obligatorio and not limpio:
        raise ErrorValidacion(f"{nombre} es obligatorio.")
    if len(limpio) > largo_maximo:
        raise ErrorValidacion(f"{nombre} es muy largo (máximo {largo_maximo} caracteres).")
    return limpio
