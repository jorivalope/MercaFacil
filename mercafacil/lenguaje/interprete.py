"""
Intérprete del lenguaje FórmulaFácil.

Lark lee el archivo gramatica.lark y GENERA el analizador (eso lo hace un
"compilador de compiladores"). Este módulo:
  1. Construye el analizador a partir de la gramática (una sola vez).
  2. Expone las fases para poder mostrarlas en la interfaz: tokens y árbol.
  3. Recorre el árbol para evaluar cada sentencia (análisis semántico + ejecución).
  4. Traduce todos los errores a mensajes en español, con línea y columna.
"""
import math
from dataclasses import dataclass, field
from functools import lru_cache

from lark import Lark, Token, Tree
from lark.exceptions import (
    LarkError,
    UnexpectedCharacters,
    UnexpectedEOF,
    UnexpectedInput,
    UnexpectedToken,
)

from mercafacil.config import IVA, VALOR_MAXIMO, ruta_recurso

LARGO_MAXIMO = 5000          # caracteres: protege contra textos gigantes
MAXIMO_SENTENCIAS = 200


class ErrorFormula(Exception):
    """Error en una fórmula escrita por el usuario. Nunca cierra el programa."""

    def __init__(self, mensaje: str, linea: int | None = None, columna: int | None = None):
        self.mensaje = mensaje
        self.linea = linea
        self.columna = columna
        ubicacion = f" (línea {linea}, columna {columna})" if linea else ""
        super().__init__(mensaje + ubicacion)


# ---------------------------------------------------------------------------
# 1. Generación del analizador
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _parser() -> Lark:
    """Lark genera un analizador LALR(1) a partir de la gramática."""
    ruta = ruta_recurso("mercafacil/lenguaje/gramatica.lark")
    gramatica = ruta.read_text(encoding="utf-8")
    return Lark(gramatica, start="programa", parser="lalr", propagate_positions=True)


# ---------------------------------------------------------------------------
# 2. Funciones y constantes del lenguaje
# ---------------------------------------------------------------------------
def _exigir_porcentaje(p: float, nombre: str, maximo_exclusivo: float | None = None):
    if p < 0:
        raise ErrorFormula(f"El porcentaje de {nombre} no puede ser negativo.")
    if maximo_exclusivo is not None and p >= maximo_exclusivo:
        raise ErrorFormula(f"El porcentaje de {nombre} debe ser menor que {maximo_exclusivo * 100:g} %.")


def _margen(costo, p):
    _exigir_porcentaje(p, "margen", 1)
    return costo / (1 - p)


def _markup(costo, p):
    _exigir_porcentaje(p, "markup")
    return costo * (1 + p)


def _descuento(valor, p):
    _exigir_porcentaje(p, "descuento")
    if p > 1:
        raise ErrorFormula("El descuento no puede ser mayor al 100 %.")
    return valor * (1 - p)


def _redondear(x, multiplo=1):
    if multiplo <= 0:
        raise ErrorFormula("El múltiplo para redondear debe ser mayor que cero.")
    return round(x / multiplo) * multiplo


def _subir(x, multiplo=1):
    if multiplo <= 0:
        raise ErrorFormula("El múltiplo para redondear debe ser mayor que cero.")
    return math.ceil(round(x / multiplo, 9)) * multiplo


def _cuota(monto, tasa, meses):
    """Cuota fija mensual (sistema francés), útil para ventas a crédito."""
    if meses <= 0 or not float(meses).is_integer():
        raise ErrorFormula("El número de meses debe ser un entero mayor que cero.")
    if tasa < 0:
        raise ErrorFormula("La tasa de interés no puede ser negativa.")
    if tasa == 0:
        return monto / meses
    return monto * tasa / (1 - (1 + tasa) ** (-meses))


def _equilibrio(fijos, precio, costo_variable):
    if precio - costo_variable <= 0:
        raise ErrorFormula("El precio debe ser mayor que el costo variable.")
    return math.ceil(round(fijos / (precio - costo_variable), 9))


def _roi(inversion, ingresos):
    if inversion == 0:
        raise ErrorFormula("La inversión no puede ser cero.")
    return (ingresos - inversion) / inversion


def _raiz(x):
    if x < 0:
        raise ErrorFormula("No existe la raíz cuadrada de un número negativo.")
    return math.sqrt(x)


def _promedio(*valores):
    return sum(valores) / len(valores)


@dataclass(frozen=True)
class Funcion:
    implementacion: object
    minimo: int
    maximo: int
    ayuda: str
    ejemplo: str


FUNCIONES: dict[str, Funcion] = {
    "iva": Funcion(lambda x: x * IVA, 1, 1, "Valor del IVA (19 %) de una base", "iva(10000)  → 1900"),
    "con_iva": Funcion(lambda x: x * (1 + IVA), 1, 1, "Suma el IVA a una base", "con_iva(10000)  → 11900"),
    "sin_iva": Funcion(lambda x: x / (1 + IVA), 1, 1, "Quita el IVA a un precio", "sin_iva(11900)  → 10000"),
    "margen": Funcion(_margen, 2, 2, "Precio con margen sobre el precio", "margen(1000, 30%)  → 1428,57"),
    "markup": Funcion(_markup, 2, 2, "Precio con markup sobre el costo", "markup(1000, 30%)  → 1300"),
    "descuento": Funcion(_descuento, 2, 2, "Aplica un descuento", "descuento(5000, 10%)  → 4500"),
    "redondear": Funcion(_redondear, 1, 2, "Redondea al múltiplo más cercano", "redondear(3217, 50)  → 3200"),
    "subir": Funcion(_subir, 1, 2, "Redondea hacia arriba al múltiplo", "subir(3217, 50)  → 3250"),
    "cuota": Funcion(_cuota, 3, 3, "Cuota mensual de un crédito", "cuota(1000000, 2%, 12)"),
    "equilibrio": Funcion(_equilibrio, 3, 3, "Unidades para punto de equilibrio",
                          "equilibrio(3000000, 5000, 3500)"),
    "roi": Funcion(_roi, 2, 2, "Retorno de la inversión (fracción)", "roi(1000000, 1500000)  → 0,5"),
    "max": Funcion(max, 1, 50, "El mayor de varios valores", "max(3, 9, 4)  → 9"),
    "min": Funcion(min, 1, 50, "El menor de varios valores", "min(3, 9, 4)  → 3"),
    "promedio": Funcion(_promedio, 1, 50, "Promedio de varios valores", "promedio(2, 4, 6)  → 4"),
    "abs": Funcion(abs, 1, 1, "Valor absoluto", "abs(-5)  → 5"),
    "raiz": Funcion(_raiz, 1, 1, "Raíz cuadrada", "raiz(81)  → 9"),
}

CONSTANTES = {"IVA": IVA}


# ---------------------------------------------------------------------------
# 3. Fases visibles: tokens y árbol
# ---------------------------------------------------------------------------
DESCRIPCION_TOKENS = {
    "NUMERO": "Número",
    "PORCENTAJE": "Porcentaje",
    "NOMBRE": "Nombre (variable o función)",
    "PLUS": "Operador suma",
    "MINUS": "Operador resta",
    "STAR": "Operador multiplicación",
    "SLASH": "Operador división",
    "CIRCUMFLEX": "Operador potencia",
    "EQUAL": "Asignación",
    "LPAR": "Paréntesis que abre",
    "RPAR": "Paréntesis que cierra",
    "COMMA": "Separador de argumentos",
    "SEMICOLON": "Fin de sentencia",
    "_NL": "Salto de línea",
}


def _validar_largo(codigo: str):
    if not codigo or not codigo.strip():
        raise ErrorFormula("Escribe al menos una fórmula. Ejemplo: precio = margen(2500, 30%)")
    if len(codigo) > LARGO_MAXIMO:
        raise ErrorFormula(f"La fórmula es demasiado larga (máximo {LARGO_MAXIMO} caracteres).")


def obtener_tokens(codigo: str) -> list[tuple[str, str, str, int, int]]:
    """Fase 1 - análisis léxico. Devuelve (tipo, descripción, texto, línea, columna)."""
    _validar_largo(codigo)
    try:
        resultado = []
        for tok in _parser().lex(codigo):
            texto = "\\n" if tok.type == "_NL" else str(tok)
            resultado.append((tok.type, DESCRIPCION_TOKENS.get(tok.type, tok.type), texto,
                              tok.line, tok.column))
        return resultado
    except LarkError as e:
        raise _traducir_error(e, codigo) from None


def obtener_arbol(codigo: str) -> Tree:
    """Fase 2 - análisis sintáctico. Devuelve el árbol que generó el parser."""
    _validar_largo(codigo)
    try:
        return _parser().parse(codigo)
    except LarkError as e:
        raise _traducir_error(e, codigo) from None
    except RecursionError:
        raise ErrorFormula("La fórmula tiene demasiados paréntesis anidados.") from None


def arbol_como_texto(arbol: Tree) -> str:
    """Dibuja el árbol con ramas, para mostrarlo en pantalla."""
    lineas: list[str] = []

    def etiqueta(nodo) -> str:
        if isinstance(nodo, Token):
            return f"{nodo.type}: {nodo}"
        return nodo.data if isinstance(nodo.data, str) else str(nodo.data)

    def dibujar(nodo, prefijo: str, es_ultimo: bool, es_raiz: bool):
        conector = "" if es_raiz else ("└── " if es_ultimo else "├── ")
        lineas.append(prefijo + conector + etiqueta(nodo))
        if isinstance(nodo, Tree):
            hijos = [h for h in nodo.children if h is not None]
            nuevo_prefijo = prefijo + ("" if es_raiz else ("    " if es_ultimo else "│   "))
            for i, hijo in enumerate(hijos):
                dibujar(hijo, nuevo_prefijo, i == len(hijos) - 1, False)

    dibujar(arbol, "", True, True)
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# 4. Evaluación (análisis semántico + ejecución)
# ---------------------------------------------------------------------------
@dataclass
class LineaResultado:
    linea: int
    texto: str            # la sentencia tal como la escribió el usuario
    variable: str | None  # nombre si fue una asignación
    valor: float


@dataclass
class ResultadoPrograma:
    lineas: list[LineaResultado] = field(default_factory=list)
    variables: dict[str, float] = field(default_factory=dict)

    @property
    def ultimo_valor(self) -> float | None:
        return self.lineas[-1].valor if self.lineas else None


class _Evaluador:
    def __init__(self, codigo: str, variables: dict[str, float] | None):
        self.codigo = codigo
        self.variables: dict[str, float] = dict(variables or {})

    def _pos(self, nodo):
        meta = getattr(nodo, "meta", None)
        if meta is not None and not getattr(meta, "empty", True):
            return meta.line, meta.column
        if isinstance(nodo, Token):
            return nodo.line, nodo.column
        return None, None

    def _error(self, mensaje: str, nodo) -> ErrorFormula:
        linea, columna = self._pos(nodo)
        return ErrorFormula(mensaje, linea, columna)

    def _comprobar(self, valor, nodo) -> float:
        if isinstance(valor, complex) or not math.isfinite(valor):
            raise self._error("El resultado no es un número válido (es infinito o imaginario).", nodo)
        if abs(valor) > VALOR_MAXIMO * 1000:
            raise self._error("El resultado es demasiado grande para un cálculo comercial.", nodo)
        return float(valor)

    def evaluar(self, nodo) -> float:
        if isinstance(nodo, Token):
            raise self._error(f"Elemento inesperado «{nodo}».", nodo)

        regla = nodo.data
        h = nodo.children

        if regla == "numero":
            return float(h[0])
        if regla == "porcentaje":
            return float(str(h[0])[:-1]) / 100
        if regla == "variable":
            nombre = str(h[0])
            if nombre in CONSTANTES:
                return CONSTANTES[nombre]
            if nombre in self.variables:
                return self.variables[nombre]
            if nombre in FUNCIONES:
                raise self._error(f"«{nombre}» es una función: úsala con paréntesis, por ejemplo {FUNCIONES[nombre].ejemplo.split('→')[0].strip()}", nodo)
            raise self._error(
                f"La variable «{nombre}» no existe. Defínela antes de usarla, por ejemplo: {nombre} = 1000", nodo
            )
        if regla == "negativo":
            return -self.evaluar(h[0])
        if regla == "factor":           # "+" unario
            return self.evaluar(h[0])

        if regla in ("suma", "resta", "multiplicacion", "division", "potencia"):
            a = self.evaluar(h[0])
            b = self.evaluar(h[1])
            try:
                if regla == "suma":
                    r = a + b
                elif regla == "resta":
                    r = a - b
                elif regla == "multiplicacion":
                    r = a * b
                elif regla == "division":
                    if b == 0:
                        raise self._error("División por cero: no se puede dividir entre 0.", nodo)
                    r = a / b
                else:
                    r = math.pow(a, b)
            except OverflowError:
                raise self._error("El resultado es demasiado grande.", nodo) from None
            except ValueError:
                raise self._error("Esa potencia no tiene un resultado real (por ejemplo, raíz de un negativo).", nodo) from None
            return self._comprobar(r, nodo)

        if regla == "llamada":
            nombre = str(h[0])
            args_nodo = h[1] if len(h) > 1 else None
            args = [self.evaluar(a) for a in args_nodo.children] if args_nodo is not None else []
            funcion = FUNCIONES.get(nombre.lower())
            if funcion is None:
                disponibles = ", ".join(sorted(FUNCIONES))
                raise self._error(f"La función «{nombre}» no existe. Funciones disponibles: {disponibles}.", nodo)
            if not funcion.minimo <= len(args) <= funcion.maximo:
                esperado = (str(funcion.minimo) if funcion.minimo == funcion.maximo
                            else f"entre {funcion.minimo} y {funcion.maximo}")
                raise self._error(
                    f"La función {nombre} necesita {esperado} valor(es) y recibió {len(args)}. "
                    f"Ejemplo: {funcion.ejemplo.split('→')[0].strip()}", nodo
                )
            try:
                r = funcion.implementacion(*args)
            except ErrorFormula as e:
                linea, columna = self._pos(nodo)
                raise ErrorFormula(e.mensaje, linea, columna) from None
            except (OverflowError, ZeroDivisionError):
                raise self._error(f"No se pudo calcular {nombre}: los valores producen un resultado inválido.", nodo) from None
            return self._comprobar(r, nodo)

        raise self._error(f"Construcción no soportada: {regla}", nodo)

    def ejecutar_programa(self, arbol: Tree) -> ResultadoPrograma:
        resultado = ResultadoPrograma()
        sentencias = [s for s in arbol.children if isinstance(s, Tree)]
        if len(sentencias) > MAXIMO_SENTENCIAS:
            raise ErrorFormula(f"Demasiadas sentencias (máximo {MAXIMO_SENTENCIAS}).")
        for s in sentencias:
            linea, _ = self._pos(s)
            texto = self._texto_de(s)
            if s.data == "asignacion":
                nombre = str(s.children[0])
                if nombre in CONSTANTES:
                    raise self._error(f"«{nombre}» es una constante del sistema y no se puede cambiar.", s)
                if nombre.lower() in FUNCIONES:
                    raise self._error(f"«{nombre}» es el nombre de una función. Usa otro nombre para la variable.", s)
                valor = self.evaluar(s.children[1])
                self.variables[nombre] = valor
                resultado.lineas.append(LineaResultado(linea or 0, texto, nombre, valor))
            else:  # "mostrar"
                valor = self.evaluar(s.children[0])
                resultado.lineas.append(LineaResultado(linea or 0, texto, None, valor))
        resultado.variables = dict(self.variables)
        return resultado

    def _texto_de(self, nodo) -> str:
        meta = getattr(nodo, "meta", None)
        if meta is not None and not getattr(meta, "empty", True):
            return self.codigo[meta.start_pos:meta.end_pos].strip()
        return ""


def ejecutar(codigo: str, variables: dict[str, float] | None = None) -> ResultadoPrograma:
    """
    Ejecuta un programa completo. Es el punto de entrada que usa la interfaz.
    Cualquier problema se devuelve como ErrorFormula, nunca como un cierre del programa.
    """
    arbol = obtener_arbol(codigo)
    try:
        return _Evaluador(codigo, variables).ejecutar_programa(arbol)
    except ErrorFormula:
        raise
    except RecursionError:
        raise ErrorFormula("La fórmula es demasiado compleja (demasiados niveles anidados).") from None
    except (ArithmeticError, ValueError, TypeError) as e:
        raise ErrorFormula(f"No se pudo calcular la fórmula: {e}") from None


# ---------------------------------------------------------------------------
# Traducción de errores de Lark al español
# ---------------------------------------------------------------------------
_NOMBRES_ESPERADOS = {
    "NUMERO": "un número", "PORCENTAJE": "un porcentaje", "NOMBRE": "un nombre",
    "PLUS": "«+»", "MINUS": "«-»", "STAR": "«*»", "SLASH": "«/»", "CIRCUMFLEX": "«^»",
    "EQUAL": "«=»", "LPAR": "«(»", "RPAR": "«)»", "COMMA": "«,»", "SEMICOLON": "«;»",
    "_NL": "un salto de línea", "$END": "el final",
}


def _traducir_error(e: LarkError, codigo: str) -> ErrorFormula:
    if isinstance(e, UnexpectedCharacters):
        caracter = codigo[e.pos_in_stream] if 0 <= e.pos_in_stream < len(codigo) else "?"
        pista = ""
        if caracter == ",":
            pista = " Recuerda: en las fórmulas el decimal se escribe con punto (12.5) y la coma separa valores."
        elif caracter == "$":
            pista = " No escribas el signo $: pon solo el número."
        return ErrorFormula(f"El carácter «{caracter}» no se reconoce.{pista}", e.line, e.column)
    if isinstance(e, UnexpectedEOF):
        return ErrorFormula("La fórmula está incompleta: falta algo al final (¿un número o un paréntesis?).")
    if isinstance(e, UnexpectedToken):
        if e.token.type == "$END":
            return ErrorFormula("La fórmula está incompleta: falta algo al final (¿un número o un paréntesis?).",
                                e.line if e.line != -1 else None, e.column if e.column != -1 else None)
        esperados = sorted({_NOMBRES_ESPERADOS.get(x, x) for x in (e.expected or []) if not x.startswith("__")})
        texto_esperado = f" Se esperaba {', '.join(esperados[:6])}." if esperados else ""
        token = "salto de línea" if e.token.type == "_NL" else str(e.token)
        if "RPAR" in (e.expected or []) and e.token.type in ("_NL", "SEMICOLON"):
            return ErrorFormula("Falta cerrar un paréntesis «)» antes del final de la línea.", e.line, e.column)
        if e.token.type == "COMMA":
            return ErrorFormula(
                "La coma solo se usa para separar valores dentro de una función, como en "
                "margen(2500, 30%). Para decimales usa punto: 2.5", e.line, e.column)
        return ErrorFormula(f"No se esperaba «{token}» en esta posición.{texto_esperado}", e.line, e.column)
    if isinstance(e, UnexpectedInput):
        return ErrorFormula("La fórmula tiene un error de escritura.", getattr(e, "line", None), getattr(e, "column", None))
    return ErrorFormula(f"Error al leer la fórmula: {e}")
