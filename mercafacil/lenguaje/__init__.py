"""
Lenguaje de fórmulas "FórmulaFácil".

Las fases del procesamiento, como en cualquier compilador o intérprete:
    texto  ->  [análisis léxico]  ->  tokens
    tokens ->  [análisis sintáctico]  ->  árbol sintáctico
    árbol  ->  [análisis semántico + evaluación]  ->  resultados
"""
from mercafacil.lenguaje.interprete import (  # noqa: F401
    ErrorFormula,
    FUNCIONES,
    ejecutar,
    obtener_arbol,
    obtener_tokens,
)
