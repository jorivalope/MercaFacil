"""
Formato de números al estilo colombiano: punto para miles y coma para decimales.
Ejemplo: 1234567.5  ->  "$ 1.234.568"
"""
import math


def _a_colombiano(texto: str) -> str:
    """Convierte '1,234,567.89' (formato inglés) en '1.234.567,89'."""
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def numero(valor: float, decimales: int = 0) -> str:
    if valor is None or not math.isfinite(valor):
        return "—"
    return _a_colombiano(f"{valor:,.{decimales}f}")


def pesos(valor: float, decimales: int = 0) -> str:
    """Formatea un valor en pesos colombianos. Los pesos casi nunca llevan centavos."""
    if valor is None or not math.isfinite(valor):
        return "—"
    signo = "-" if valor < 0 else ""
    # round() evita que -0,4 se muestre como "-$ 0"
    if round(abs(valor), decimales) == 0:
        signo = ""
    return f"{signo}$ {numero(abs(valor), decimales)}"


def porcentaje(fraccion: float, decimales: int = 1) -> str:
    """Recibe una fracción (0.19) y devuelve '19,0 %'."""
    if fraccion is None or not math.isfinite(fraccion):
        return "—"
    return f"{numero(fraccion * 100, decimales)} %"


def cantidad(valor: float) -> str:
    """Muestra cantidades sin decimales innecesarios: 3 -> '3', 2.5 -> '2,5'."""
    if valor is None or not math.isfinite(valor):
        return "—"
    if float(valor).is_integer():
        return numero(valor, 0)
    return numero(valor, 2).rstrip("0").rstrip(",")
