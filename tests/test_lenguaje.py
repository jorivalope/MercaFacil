"""Pruebas del lenguaje FórmulaFácil (análisis léxico, sintáctico y evaluación)."""
import unittest

from mercafacil.lenguaje import ErrorFormula, ejecutar, obtener_arbol, obtener_tokens


class TestLexico(unittest.TestCase):
    def test_tokens(self):
        tipos = [t[0] for t in obtener_tokens("precio = 2500 * 19%")]
        self.assertEqual(tipos, ["NOMBRE", "EQUAL", "NUMERO", "STAR", "PORCENTAJE"])

    def test_caracter_invalido(self):
        with self.assertRaises(ErrorFormula) as ctx:
            obtener_tokens("precio = $2500")
        self.assertEqual(ctx.exception.columna, 10)


class TestSintactico(unittest.TestCase):
    def test_precedencia(self):
        arbol = obtener_arbol("1 + 2 * 3")
        expresion = arbol.children[0].children[0]               # programa -> mostrar -> expresión
        self.assertEqual(expresion.data, "suma")                 # la suma queda arriba
        self.assertEqual(expresion.children[1].data, "multiplicacion")
        self.assertEqual(ejecutar("1 + 2 * 3").ultimo_valor, 7)
        self.assertEqual(ejecutar("(1 + 2) * 3").ultimo_valor, 9)
        self.assertEqual(ejecutar("2 ^ 3 ^ 2").ultimo_valor, 512)  # asociativa a la derecha
        self.assertEqual(ejecutar("-2 ^ 2").ultimo_valor, -4)

    def test_errores_de_sintaxis(self):
        for codigo in ["3 +* 4", "x = ", "(1 + 2", "1 2", "margen(1000 30%)", "2,5 * 3", "= 5"]:
            with self.subTest(codigo=codigo), self.assertRaises(ErrorFormula):
                ejecutar(codigo)


class TestEvaluacion(unittest.TestCase):
    def test_programa_completo(self):
        r = ejecutar("costo = 2500\nprecio = margen(costo, 30%)  # comentario\nfinal = con_iva(precio); subir(final, 50)")
        self.assertEqual(r.variables["costo"], 2500)
        self.assertAlmostEqual(r.variables["precio"], 3571.4286, places=3)
        self.assertEqual(r.ultimo_valor, 4250)
        self.assertEqual(len(r.lineas), 4)

    def test_funciones(self):
        self.assertAlmostEqual(ejecutar("iva(10000)").ultimo_valor, 1900)
        self.assertAlmostEqual(ejecutar("sin_iva(11900)").ultimo_valor, 10000)
        self.assertAlmostEqual(ejecutar("descuento(5000, 10%)").ultimo_valor, 4500)
        self.assertEqual(ejecutar("equilibrio(3000000, 5000, 3500)").ultimo_valor, 2000)
        self.assertAlmostEqual(ejecutar("cuota(1200, 0%, 12)").ultimo_valor, 100)
        self.assertEqual(ejecutar("max(3, 9, 4)").ultimo_valor, 9)

    def test_errores_semanticos(self):
        casos = ["y + 1", "10 / 0", "10 ^ 10 ^ 10", "(-8) ^ 0.5", "margen(100, 100%)", "foo(1)", "max()",
                 "IVA = 3", "iva = 2", "raiz(-1)", "cuota(1000, 2%, 0)", "iva"]
        for codigo in casos:
            with self.subTest(codigo=codigo), self.assertRaises(ErrorFormula):
                ejecutar(codigo)

    def test_entradas_extremas(self):
        with self.assertRaises(ErrorFormula):
            ejecutar("")
        with self.assertRaises(ErrorFormula):
            ejecutar("1+" * 3000 + "1")      # demasiado largo
        with self.assertRaises(ErrorFormula):
            ejecutar("-" * 4000 + "1")       # anidamiento extremo
        self.assertEqual(ejecutar("(" * 200 + "1" + ")" * 200).ultimo_valor, 1)


if __name__ == "__main__":
    unittest.main()
