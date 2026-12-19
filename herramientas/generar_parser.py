"""
Demostración del "compilador de compiladores".

Lark toma la gramática (gramatica.lark) y GENERA el código fuente de un analizador
LALR(1) completo en Python, que funciona incluso sin tener Lark instalado.
Es exactamente lo que hacen herramientas clásicas como Yacc/Bison o ANTLR.

Ejecutar:  python herramientas/generar_parser.py
Resultado: herramientas/generado/parser_formulafacil.py  (código generado automáticamente)
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
GRAMATICA = RAIZ / "mercafacil" / "lenguaje" / "gramatica.lark"
SALIDA = RAIZ / "herramientas" / "generado" / "parser_formulafacil.py"


def main():
    SALIDA.parent.mkdir(exist_ok=True)
    resultado = subprocess.run(
        [sys.executable, "-m", "lark.tools.standalone", "-s", "programa", str(GRAMATICA)],
        capture_output=True, text=True, encoding="utf-8",
    )
    if resultado.returncode != 0:
        print(resultado.stderr)
        sys.exit(1)
    SALIDA.write_text(resultado.stdout, encoding="utf-8")
    lineas = resultado.stdout.count("\n")
    print(f"Lark generó {lineas:,} líneas".replace(",", ".") + f" de código del analizador en: {SALIDA.relative_to(RAIZ)}")

    # Prueba rápida: el analizador generado funciona por sí solo, sin la librería Lark.
    sys.path.insert(0, str(SALIDA.parent))
    import parser_formulafacil  # noqa: E402
    arbol = parser_formulafacil.Lark_StandAlone().parse("precio = margen(2500, 30%)\n")
    print("Prueba del analizador generado:")
    print(arbol.pretty())


if __name__ == "__main__":
    main()
