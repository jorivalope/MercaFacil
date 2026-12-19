"""Pruebas de los cálculos del negocio y de la validación de datos."""
import unittest

from mercafacil.logica import indicadores as ind
from mercafacil.logica.formato import pesos, porcentaje
from mercafacil.logica.precios import (MODO_MARGEN, MODO_MARKUP, analizar_precio_existente,
                                       calcular_precio_venta)
from mercafacil.logica.validacion import ErrorValidacion, parsear_numero, parsear_porcentaje
from mercafacil.logica.ventas import Item, calcular_cambio, calcular_totales


class TestValidacion(unittest.TestCase):
    def test_formatos_colombianos(self):
        self.assertEqual(parsear_numero("1.500.000"), 1_500_000)
        self.assertEqual(parsear_numero("$ 2.500"), 2500)
        self.assertEqual(parsear_numero("2.500,75"), 2500.75)
        self.assertEqual(parsear_numero("12,5"), 12.5)
        self.assertEqual(parsear_numero("12.5"), 12.5)
        self.assertEqual(parsear_numero("1,500,000"), 1_500_000)
        self.assertAlmostEqual(parsear_porcentaje("19%"), 0.19)

    def test_peor_usuario(self):
        """Todo lo que podría escribir un usuario malintencionado debe dar ErrorValidacion."""
        malos = ["", "   ", "abc", "12abc", "nan", "inf", "-inf", "1e5", "1e999", "--5", "5-", "..", ",",
                 "1.2.3,4,5", "∞", "١٢٣", "0x10", "None", "99999999999999999999"]
        for texto in malos:
            with self.subTest(texto=texto), self.assertRaises(ErrorValidacion):
                parsear_numero(texto)

    def test_limites(self):
        with self.assertRaises(ErrorValidacion):
            parsear_numero("-5")
        with self.assertRaises(ErrorValidacion):
            parsear_numero("0", permitir_cero=False)
        with self.assertRaises(ErrorValidacion):
            parsear_numero("2.5", entero=True)
        with self.assertRaises(ErrorValidacion):
            parsear_porcentaje("100", permitir_maximo=False)
        with self.assertRaises(ErrorValidacion):
            parsear_porcentaje("150")
        self.assertEqual(parsear_numero("", obligatorio=False, por_defecto=7), 7)


class TestPrecios(unittest.TestCase):
    def test_margen(self):
        r = calcular_precio_venta(1000, 0.30, MODO_MARGEN, iva=0.19)
        self.assertAlmostEqual(r.precio_sin_iva, 1428.5714, places=3)
        self.assertAlmostEqual(r.precio_final, 1428.5714 * 1.19, places=2)
        self.assertAlmostEqual(r.margen_real, 0.30)

    def test_markup(self):
        r = calcular_precio_venta(1000, 0.30, MODO_MARKUP, iva=0.19)
        self.assertAlmostEqual(r.precio_sin_iva, 1300)
        self.assertAlmostEqual(r.precio_final, 1547)
        self.assertAlmostEqual(r.markup_real, 0.30)

    def test_descuento_antes_de_iva(self):
        r = calcular_precio_venta(1000, 0.30, MODO_MARKUP, descuento=0.10, iva=0.19)
        self.assertAlmostEqual(r.base_gravable, 1170)
        self.assertAlmostEqual(r.iva_valor, 1170 * 0.19)

    def test_redondeo_cuadra(self):
        r = calcular_precio_venta(8400, 0.30, MODO_MARGEN, descuento=0.05, iva=0.19, redondeo=50)
        self.assertEqual(r.precio_final % 50, 0)
        # Las filas del desglose deben sumar exactamente el precio final
        self.assertAlmostEqual(r.base_gravable + r.iva_valor + r.ajuste_redondeo, r.precio_final)

    def test_errores(self):
        with self.assertRaises(ErrorValidacion):
            calcular_precio_venta(0, 0.3)
        with self.assertRaises(ErrorValidacion):
            calcular_precio_venta(1000, 1.0, MODO_MARGEN)   # margen 100 % = división por cero
        with self.assertRaises(ErrorValidacion):
            calcular_precio_venta(1000, 0.3, descuento=1.0)

    def test_advierte_perdida(self):
        r = calcular_precio_venta(1000, 0.10, MODO_MARKUP, descuento=0.5)
        self.assertTrue(r.vende_a_perdida)
        self.assertTrue(r.advertencias)

    def test_analisis_inverso(self):
        a = analizar_precio_existente(1000, 1547, 0.19)
        self.assertAlmostEqual(a.ganancia, 300)
        self.assertAlmostEqual(a.markup, 0.30)


class TestIndicadores(unittest.TestCase):
    def test_punto_equilibrio(self):
        r = ind.punto_equilibrio(3_000_000, 5000, 3500)
        self.assertEqual(r.unidades, 2000)
        self.assertEqual(r.ventas_pesos, 10_000_000)
        with self.assertRaises(ErrorValidacion):
            ind.punto_equilibrio(3_000_000, 3000, 3500)

    def test_roi_cac(self):
        self.assertAlmostEqual(ind.roi(1000, 1500).roi, 0.5)
        with self.assertRaises(ErrorValidacion):
            ind.roi(0, 100)
        r = ind.cac(300_000, 40, 3000)
        self.assertEqual(r.cac, 7500)
        self.assertAlmostEqual(r.compras_para_recuperar, 2.5)
        with self.assertRaises(ErrorValidacion):
            ind.cac(300_000, 0)

    def test_utilidad(self):
        u = ind.utilidad(1_000_000, 700_000, 200_000)
        self.assertEqual(u.utilidad_neta, 100_000)
        self.assertEqual(ind.utilidad(0, 0, 0).margen_neto, 0)


class TestVentas(unittest.TestCase):
    def test_totales(self):
        t = calcular_totales([Item("A", 2, 1190, 800), Item("B", 1, 2380, 1500)], 0.10, iva=0.19)
        self.assertAlmostEqual(t.subtotal, 4760)
        self.assertAlmostEqual(t.total, 4284)
        self.assertAlmostEqual(t.base, 3600)
        self.assertAlmostEqual(t.utilidad, 3600 - 3100)

    def test_cambio(self):
        self.assertEqual(calcular_cambio(9500, 10000), 500)
        with self.assertRaises(ErrorValidacion):
            calcular_cambio(9500, 9000)


class TestFormato(unittest.TestCase):
    def test_pesos(self):
        self.assertEqual(pesos(1234567.6), "$ 1.234.568")
        self.assertEqual(pesos(-500), "-$ 500")
        self.assertEqual(pesos(-0.3), "$ 0")
        self.assertEqual(porcentaje(0.19), "19,0 %")
        self.assertEqual(pesos(float("nan")), "—")


if __name__ == "__main__":
    unittest.main()
