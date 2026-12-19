"""Pruebas de la base de datos: ventas, inventario automático, caja y cotizaciones."""
import unittest

from mercafacil.datos.db import PRODUCTOS_INICIALES, conectar
from mercafacil.datos.repositorio import Repositorio
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.logica.ventas import Item


class TestRepositorio(unittest.TestCase):
    def setUp(self):
        self.repo = Repositorio(conectar(":memory:"))   # base de datos temporal en memoria
        self.arroz = next(p for p in self.repo.listar_productos() if p["codigo"] == "7701001")

    def _item(self, producto, cantidad):
        return Item(producto["nombre"], cantidad, producto["precio"], producto["costo"], producto["id"])

    def test_datos_iniciales(self):
        self.assertEqual(len(self.repo.listar_productos()), len(PRODUCTOS_INICIALES))

    def test_venta_descuenta_inventario(self):
        stock = self.arroz["stock"]
        venta_id = self.repo.registrar_venta([self._item(self.arroz, 3)], 0, "Efectivo", 100_000)
        self.assertEqual(self.repo.obtener_producto(self.arroz["id"])["stock"], stock - 3)
        venta, detalle = self.repo.obtener_venta(venta_id)
        self.assertAlmostEqual(venta["cambio"], 100_000 - 3 * self.arroz["precio"])
        self.assertEqual(len(detalle), 1)

    def test_venta_sin_stock_no_guarda_nada(self):
        stock = self.arroz["stock"]
        with self.assertRaises(ErrorValidacion):
            self.repo.registrar_venta([self._item(self.arroz, stock + 1)], 0, "Efectivo", 10**9)
        self.assertEqual(self.repo.obtener_producto(self.arroz["id"])["stock"], stock)
        self.assertEqual(self.repo.resumen_dia()["n"], 0)

    def test_dinero_insuficiente(self):
        with self.assertRaises(ErrorValidacion):
            self.repo.registrar_venta([self._item(self.arroz, 1)], 0, "Efectivo", 100)

    def test_alerta_stock_bajo(self):
        antes = len(self.repo.productos_stock_bajo())
        cantidad = self.arroz["stock"] - self.arroz["stock_minimo"]
        self.repo.registrar_venta([self._item(self.arroz, cantidad)], 0, "Tarjeta", 0)
        self.assertEqual(len(self.repo.productos_stock_bajo()), antes + 1)

    def test_caja(self):
        self.repo.abrir_caja(50_000)
        with self.assertRaises(ErrorValidacion):
            self.repo.abrir_caja(50_000)
        self.repo.registrar_venta([self._item(self.arroz, 1)], 0, "Efectivo", 10_000)
        r = self.repo.cerrar_caja(50_000 + self.arroz["precio"] - 100)
        self.assertAlmostEqual(r["diferencia"], -100)
        with self.assertRaises(ErrorValidacion):
            self.repo.cerrar_caja(0)

    def test_producto_codigo_repetido_y_precio(self):
        with self.assertRaises(ErrorValidacion):
            self.repo.guardar_producto("7701001", "Otro", "X", 1000, 2000, 1, 1)
        with self.assertRaises(ErrorValidacion):
            self.repo.guardar_producto("NUEVO", "Pérdida", "X", 2000, 1000, 1, 1)
        nuevo = self.repo.guardar_producto("NUEVO", "Bueno", "X", 1000, 2000, 1, 1)
        self.repo.eliminar_producto(nuevo)
        # El código de un producto eliminado se puede volver a usar
        self.repo.guardar_producto("NUEVO", "Bueno 2", "X", 1000, 2000, 1, 1)

    def test_cotizacion(self):
        cot_id = self.repo.guardar_cotizacion("Cliente", "", "", [Item("Domicilio", 1, 5000)], 0.1, 15)
        cot, items = self.repo.obtener_cotizacion(cot_id)
        self.assertAlmostEqual(cot["total"], 4500)
        self.assertEqual(len(items), 1)

    def test_sql_injection_en_busqueda(self):
        self.repo.listar_productos("'; DROP TABLE productos; --")
        self.assertTrue(self.repo.listar_productos())


if __name__ == "__main__":
    unittest.main()
