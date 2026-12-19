"""
Toma capturas de pantalla de cada sección con datos de ejemplo (para el manual).
Usa una base de datos temporal: no toca los datos reales de la tienda.

Ejecutar:  python herramientas/tomar_capturas.py
Resultado: docs/capturas/*.png
"""
import os
import random
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from PIL import ImageGrab  # noqa: E402

from mercafacil.datos.db import conectar  # noqa: E402
from mercafacil.datos.repositorio import Repositorio  # noqa: E402
from mercafacil.logica.ventas import Item, calcular_totales  # noqa: E402
from mercafacil.ui import app as modulo_app  # noqa: E402

SALIDA = RAIZ / "docs" / "capturas"


def datos_de_ejemplo(repo: Repositorio) -> None:
    random.seed(7)
    productos = repo.listar_productos()
    for dias_atras in range(25, -1, -1):
        for _ in range(random.randint(4, 10)):
            items = [Item(p["nombre"], random.randint(1, 3), p["precio"], p["costo"], p["id"])
                     for p in random.sample(productos, 3)]
            t = calcular_totales(items)
            fecha = (datetime.now() - timedelta(days=dias_atras)).replace(
                hour=random.randint(7, 20), minute=random.randint(0, 59))
            cursor = repo.cx.execute(
                "INSERT INTO ventas (fecha, subtotal, descuento, total, base, iva, costo, metodo_pago, recibido) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (fecha.strftime("%Y-%m-%d %H:%M:%S"), t.subtotal, 0, t.total, t.base, t.iva, t.costo,
                 random.choice(["Efectivo", "Efectivo", "Tarjeta", "Nequi / Daviplata"]), t.total))
            for i in items:
                repo.cx.execute("INSERT INTO detalle_venta (venta_id, producto_id, nombre, cantidad, precio, costo) "
                                "VALUES (?,?,?,?,?,?)",
                                (cursor.lastrowid, i.producto_id, i.nombre, i.cantidad, i.precio, i.costo))
    repo.cx.commit()
    repo.abrir_caja(100_000)
    repo.guardar_cotizacion("Restaurante El Sazón", "900.555.123-4", "3105551234",
                            [Item("Arroz Diana 500 g", 20, 2800), Item("Aceite girasol 1 L", 6, 11900),
                             Item("Domicilio", 1, 5000)], 0.05, 15)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    repo = Repositorio(conectar(os.path.join(tempfile.mkdtemp(), "capturas.db")))
    datos_de_ejemplo(repo)
    app = modulo_app.App(repo)

    def captura(nombre):
        app.update()
        x, y, w, h = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
        ImageGrab.grab((x, y, x + w, y + h), all_screens=True).save(SALIDA / f"{nombre}.png")
        print("captura:", nombre)

    pasos = []

    def paso(espera_ms):
        def decorador(funcion):
            pasos.append((funcion, espera_ms))
            return funcion
        return decorador

    @paso(3500)   # espera a que termine la animación del saludo
    def inicio():
        app.mostrar("inicio")

    @paso(300)
    def precios_error():
        captura("01_inicio")
        app.mostrar("precios")
        v = app.vistas["precios"]
        v.c_nombre.poner("Café molido 250 g")
        v.c_costo.poner("8.400")
        v.c_porcentaje.poner("treinta")
        v.c_porcentaje._validar_en_vivo()

    @paso(900)
    def precios():
        captura("02_precio_error")
        v = app.vistas["precios"]
        v.c_porcentaje.poner("30")
        v.c_descuento.poner("5")
        v.calcular()

    @paso(400)
    def ventas():
        captura("03_precio")
        app.mostrar("ventas")
        v = app.vistas["ventas"]
        for indice, cant in ((0, "2"), (3, "1"), (6, "3")):
            v.catalogo.tree.selection_set(v.catalogo.tree.get_children()[indice])
            v.c_cantidad.poner(cant)
            v.agregar()
        v.c_recibido.poner("100.000")
        v._actualizar_totales()

    @paso(400)
    def inventario():
        captura("04_vender")
        app.mostrar("inventario")

    @paso(400)
    def caja():
        captura("05_inventario")
        app.mostrar("caja")

    @paso(400)
    def cotizaciones():
        captura("06_caja")
        app.mostrar("cotizaciones")
        q = app.vistas["cotizaciones"]
        q.c_cliente.poner("Tienda escolar Los Pinos")
        q.combo.set("Galletas de soda x 6")
        q.c_cant.poner("12")
        q.agregar_producto()
        q.combo.set("Agua en botella 600 ml")
        q.c_cant.poner("24")
        q.agregar_producto()

    @paso(1000)
    def equilibrio():
        captura("07_cotizaciones")
        app.mostrar("indicadores")
        n = app.vistas["indicadores"]
        n.pe_fijos.poner("3.550.000")
        n.pe_precio.poner("5.000")
        n.pe_costo.poner("3.600")
        n.calcular_equilibrio()

    @paso(1000)
    def utilidad():
        captura("08_equilibrio")
        n = app.vistas["indicadores"]
        n.pestanas.set("Utilidad del mes")
        n.ut_gastos.poner("3.500.000")
        n.calcular_utilidad()

    @paso(400)
    def formulas():
        captura("09_utilidad")
        app.mostrar("formulas")
        app.vistas["formulas"].cargar_ejemplo("Precio con margen e IVA")

    @paso(400)
    def formulas_arbol():
        captura("10_formulas")
        app.vistas["formulas"].fases.set("2. Árbol (sintáctico)")

    @paso(400)
    def formulas_error():
        captura("11_formulas_arbol")
        f = app.vistas["formulas"]
        f.cargar_ejemplo("Ejemplo con error")
        f.fases.set("1. Tokens (léxico)")

    @paso(300)
    def historial():
        captura("12_formulas_error")
        app.mostrar("historial")

    @paso(3500)
    def oscuro():
        captura("13_historial")
        app._alternar_tema_teclado()
        app.mostrar("inicio")

    @paso(300)
    def fin():
        captura("14_modo_oscuro")
        app._alternar_tema_teclado()
        app.destroy()

    def ejecutar(i=0):
        funcion, espera = pasos[i]
        funcion()
        if i + 1 < len(pasos):
            app.after(espera, ejecutar, i + 1)

    app.after(1000, ejecutar)
    app.mainloop()


if __name__ == "__main__":
    main()
