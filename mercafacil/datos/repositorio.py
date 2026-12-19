"""
Repositorio: todas las consultas a la base de datos en un solo lugar.

La interfaz nunca escribe SQL directamente; le pide al repositorio lo que necesita.
Así, si mañana se cambia SQLite por otra base de datos, solo cambia este archivo.
"""
import sqlite3
from datetime import date, datetime

from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.logica.ventas import Item, calcular_cambio, calcular_totales


def _hoy() -> str:
    return date.today().isoformat()


class Repositorio:
    def __init__(self, conexion: sqlite3.Connection):
        self.cx = conexion

    # ======================================================================
    # Productos e inventario
    # ======================================================================
    def listar_productos(self, filtro: str = "", solo_stock_bajo: bool = False) -> list[sqlite3.Row]:
        sql = "SELECT * FROM productos WHERE activo = 1"
        parametros: list = []
        if filtro.strip():
            sql += " AND (nombre LIKE ? OR codigo LIKE ? OR categoria LIKE ?)"
            patron = f"%{filtro.strip()}%"
            parametros += [patron, patron, patron]
        if solo_stock_bajo:
            sql += " AND stock <= stock_minimo"
        sql += " ORDER BY nombre COLLATE NOCASE"
        return self.cx.execute(sql, parametros).fetchall()

    def obtener_producto(self, producto_id: int) -> sqlite3.Row | None:
        return self.cx.execute("SELECT * FROM productos WHERE id = ?", (producto_id,)).fetchone()

    def categorias(self) -> list[str]:
        filas = self.cx.execute(
            "SELECT DISTINCT categoria FROM productos WHERE activo = 1 ORDER BY categoria"
        ).fetchall()
        return [f["categoria"] for f in filas]

    def guardar_producto(self, codigo: str, nombre: str, categoria: str, costo: float,
                         precio: float, stock: float, stock_minimo: float,
                         producto_id: int | None = None) -> int:
        """Crea un producto nuevo o actualiza uno existente."""
        if precio <= costo:
            raise ErrorValidacion(
                "El precio de venta debe ser mayor que el costo; si no, el producto se vende a pérdida."
            )
        repetido = self.cx.execute(
            "SELECT id, activo FROM productos WHERE codigo = ? AND id IS NOT ?", (codigo, producto_id)
        ).fetchone()
        if repetido and repetido["activo"]:
            raise ErrorValidacion(f"Ya existe otro producto con el código «{codigo}».")
        with self.cx:
            if repetido:   # el código era de un producto eliminado: se libera
                self.cx.execute("UPDATE productos SET codigo = codigo || '-borrado-' || id WHERE id = ?",
                                (repetido["id"],))
            if producto_id is None:
                cursor = self.cx.execute(
                    "INSERT INTO productos (codigo, nombre, categoria, costo, precio, stock, stock_minimo) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (codigo, nombre, categoria, costo, precio, stock, stock_minimo),
                )
                nuevo_id = cursor.lastrowid
                if stock:
                    self._movimiento(nuevo_id, stock, "Inventario inicial")
                return nuevo_id
            anterior = self.obtener_producto(producto_id)
            self.cx.execute(
                "UPDATE productos SET codigo=?, nombre=?, categoria=?, costo=?, precio=?, stock=?, "
                "stock_minimo=? WHERE id=?",
                (codigo, nombre, categoria, costo, precio, stock, stock_minimo, producto_id),
            )
            if anterior and anterior["stock"] != stock:
                self._movimiento(producto_id, stock - anterior["stock"], "Ajuste manual")
            return producto_id

    def cambiar_imagen(self, producto_id: int, nombre_archivo: str) -> None:
        """Guarda el nombre del archivo de la foto del producto ('' vuelve al ícono por defecto)."""
        with self.cx:
            self.cx.execute("UPDATE productos SET imagen = ? WHERE id = ?", (nombre_archivo, producto_id))

    def eliminar_producto(self, producto_id: int) -> None:
        # Borrado lógico: el producto se oculta pero las ventas antiguas conservan su historia.
        with self.cx:
            self.cx.execute("UPDATE productos SET activo = 0 WHERE id = ?", (producto_id,))

    def agregar_stock(self, producto_id: int, cantidad: float, motivo: str = "Compra a proveedor") -> None:
        if cantidad <= 0:
            raise ErrorValidacion("La cantidad a agregar debe ser mayor que cero.")
        with self.cx:
            self.cx.execute("UPDATE productos SET stock = ROUND(stock + ?, 3) WHERE id = ?",
                            (cantidad, producto_id))
            self._movimiento(producto_id, cantidad, motivo)

    def _movimiento(self, producto_id: int, cantidad: float, motivo: str) -> None:
        self.cx.execute(
            "INSERT INTO movimientos_inventario (producto_id, cantidad, motivo) VALUES (?, ?, ?)",
            (producto_id, cantidad, motivo),
        )

    def productos_stock_bajo(self) -> list[sqlite3.Row]:
        return self.listar_productos(solo_stock_bajo=True)

    def valor_inventario(self) -> tuple[float, float]:
        """(valor al costo, valor a precio de venta) de todo el inventario."""
        fila = self.cx.execute(
            "SELECT COALESCE(SUM(stock * costo), 0) AS costo, COALESCE(SUM(stock * precio), 0) AS venta "
            "FROM productos WHERE activo = 1"
        ).fetchone()
        return fila["costo"], fila["venta"]

    # ======================================================================
    # Ventas
    # ======================================================================
    def registrar_venta(self, items: list[Item], descuento_pct: float, metodo_pago: str,
                        recibido: float) -> int:
        """
        Registra una venta y descuenta el inventario automáticamente.
        Todo ocurre en una TRANSACCIÓN: o se guarda todo, o no se guarda nada.
        """
        if not items:
            raise ErrorValidacion("El carrito está vacío. Agrega al menos un producto.")

        # Verifica el stock sumando todas las líneas del mismo producto.
        pedidos: dict[int, float] = {}
        for item in items:
            if item.producto_id is not None:
                pedidos[item.producto_id] = pedidos.get(item.producto_id, 0) + item.cantidad
        for producto_id, cantidad in pedidos.items():
            producto = self.obtener_producto(producto_id)
            if producto is None or not producto["activo"]:
                raise ErrorValidacion("Uno de los productos del carrito ya no existe en el inventario.")
            if cantidad > producto["stock"]:
                raise ErrorValidacion(
                    f"No hay suficiente «{producto['nombre']}». Pides {cantidad:g} y solo hay "
                    f"{producto['stock']:g} en inventario."
                )

        totales = calcular_totales(items, descuento_pct)
        if metodo_pago == "Efectivo":
            cambio = calcular_cambio(totales.total, recibido)
        else:
            recibido, cambio = totales.total, 0.0

        with self.cx:
            cursor = self.cx.execute(
                "INSERT INTO ventas (fecha, subtotal, descuento_pct, descuento, total, base, iva, costo, "
                "metodo_pago, recibido, cambio) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), totales.subtotal, descuento_pct,
                 totales.descuento, totales.total, totales.base, totales.iva, totales.costo,
                 metodo_pago, recibido, cambio),
            )
            venta_id = cursor.lastrowid
            for item in items:
                self.cx.execute(
                    "INSERT INTO detalle_venta (venta_id, producto_id, nombre, cantidad, precio, costo) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (venta_id, item.producto_id, item.nombre, item.cantidad, item.precio, item.costo),
                )
                if item.producto_id is not None:
                    # ROUND y MAX evitan restos como -0,0000001 por el redondeo de los decimales.
                    self.cx.execute("UPDATE productos SET stock = MAX(0, ROUND(stock - ?, 3)) WHERE id = ?",
                                    (item.cantidad, item.producto_id))
                    self._movimiento(item.producto_id, -item.cantidad, f"Venta #{venta_id}")
        return venta_id

    def obtener_venta(self, venta_id: int) -> tuple[sqlite3.Row, list[sqlite3.Row]]:
        venta = self.cx.execute("SELECT * FROM ventas WHERE id = ?", (venta_id,)).fetchone()
        detalle = self.cx.execute("SELECT * FROM detalle_venta WHERE venta_id = ?", (venta_id,)).fetchall()
        return venta, detalle

    def ventas_del_dia(self, dia: str | None = None) -> list[sqlite3.Row]:
        return self.cx.execute(
            "SELECT * FROM ventas WHERE date(fecha) = ? ORDER BY fecha DESC", (dia or _hoy(),)
        ).fetchall()

    def listar_ventas(self, desde: str, hasta: str) -> list[sqlite3.Row]:
        return self.cx.execute(
            "SELECT * FROM ventas WHERE date(fecha) BETWEEN ? AND ? ORDER BY fecha DESC", (desde, hasta)
        ).fetchall()

    def resumen_periodo(self, desde: str, hasta: str) -> dict:
        fila = self.cx.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(total),0) AS total, COALESCE(SUM(base),0) AS base, "
            "COALESCE(SUM(iva),0) AS iva, COALESCE(SUM(costo),0) AS costo, "
            "COALESCE(SUM(descuento),0) AS descuento, "
            "COALESCE(SUM(CASE WHEN metodo_pago='Efectivo' THEN total ELSE 0 END),0) AS efectivo "
            "FROM ventas WHERE date(fecha) BETWEEN ? AND ?",
            (desde, hasta),
        ).fetchone()
        resumen = dict(fila)
        resumen["utilidad"] = resumen["base"] - resumen["costo"]
        resumen["ticket_promedio"] = resumen["total"] / resumen["n"] if resumen["n"] else 0
        return resumen

    def resumen_dia(self, dia: str | None = None) -> dict:
        d = dia or _hoy()
        return self.resumen_periodo(d, d)

    def ventas_por_dia(self, desde: str, hasta: str) -> list[sqlite3.Row]:
        return self.cx.execute(
            "SELECT date(fecha) AS dia, SUM(total) AS total, SUM(base - costo) AS utilidad "
            "FROM ventas WHERE date(fecha) BETWEEN ? AND ? GROUP BY date(fecha) ORDER BY dia",
            (desde, hasta),
        ).fetchall()

    def top_productos(self, desde: str, hasta: str, limite: int = 5) -> list[sqlite3.Row]:
        return self.cx.execute(
            "SELECT d.nombre, SUM(d.cantidad) AS unidades, SUM(d.cantidad * d.precio) AS vendido "
            "FROM detalle_venta d JOIN ventas v ON v.id = d.venta_id "
            "WHERE date(v.fecha) BETWEEN ? AND ? GROUP BY d.nombre ORDER BY vendido DESC LIMIT ?",
            (desde, hasta, limite),
        ).fetchall()

    # ======================================================================
    # Caja
    # ======================================================================
    def caja_de_hoy(self) -> sqlite3.Row | None:
        return self.cx.execute("SELECT * FROM caja WHERE fecha = ?", (_hoy(),)).fetchone()

    def abrir_caja(self, base: float) -> None:
        if self.caja_de_hoy():
            raise ErrorValidacion("La caja de hoy ya fue abierta.")
        with self.cx:
            self.cx.execute("INSERT INTO caja (fecha, base) VALUES (?, ?)", (_hoy(), base))

    def efectivo_esperado(self) -> float:
        caja = self.caja_de_hoy()
        if not caja:
            return 0.0
        return caja["base"] + self.resumen_dia()["efectivo"]

    def cerrar_caja(self, contado: float) -> dict:
        caja = self.caja_de_hoy()
        if not caja:
            raise ErrorValidacion("Primero abre la caja de hoy.")
        if caja["cerrada_en"]:
            raise ErrorValidacion("La caja de hoy ya está cerrada.")
        esperado = self.efectivo_esperado()
        diferencia = contado - esperado
        with self.cx:
            self.cx.execute(
                "UPDATE caja SET cerrada_en = datetime('now','localtime'), esperado = ?, contado = ?, "
                "diferencia = ? WHERE id = ?",
                (esperado, contado, diferencia, caja["id"]),
            )
        return {"base": caja["base"], "esperado": esperado, "contado": contado, "diferencia": diferencia}

    def historial_cajas(self, limite: int = 30) -> list[sqlite3.Row]:
        return self.cx.execute("SELECT * FROM caja ORDER BY fecha DESC LIMIT ?", (limite,)).fetchall()

    # ======================================================================
    # Cotizaciones
    # ======================================================================
    def guardar_cotizacion(self, cliente: str, documento: str, telefono: str, items: list[Item],
                           descuento_pct: float, validez_dias: int) -> int:
        if not items:
            raise ErrorValidacion("La cotización no tiene productos.")
        t = calcular_totales(items, descuento_pct)
        with self.cx:
            cursor = self.cx.execute(
                "INSERT INTO cotizaciones (fecha, cliente, documento, telefono, descuento_pct, subtotal, "
                "descuento, total, base, iva, validez_dias) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), cliente, documento, telefono,
                 descuento_pct, t.subtotal, t.descuento, t.total, t.base, t.iva, validez_dias),
            )
            cot_id = cursor.lastrowid
            self.cx.executemany(
                "INSERT INTO detalle_cotizacion (cotizacion_id, nombre, cantidad, precio) VALUES (?, ?, ?, ?)",
                [(cot_id, i.nombre, i.cantidad, i.precio) for i in items],
            )
        return cot_id

    def listar_cotizaciones(self, filtro: str = "") -> list[sqlite3.Row]:
        patron = f"%{filtro.strip()}%"
        return self.cx.execute(
            "SELECT * FROM cotizaciones WHERE cliente LIKE ? OR documento LIKE ? OR CAST(id AS TEXT) LIKE ? "
            "ORDER BY id DESC",
            (patron, patron, patron),
        ).fetchall()

    def obtener_cotizacion(self, cot_id: int) -> tuple[sqlite3.Row | None, list[sqlite3.Row]]:
        cot = self.cx.execute("SELECT * FROM cotizaciones WHERE id = ?", (cot_id,)).fetchone()
        items = self.cx.execute(
            "SELECT * FROM detalle_cotizacion WHERE cotizacion_id = ?", (cot_id,)
        ).fetchall()
        return cot, items

    # ======================================================================
    # Historial de cálculos
    # ======================================================================
    def registrar_historial(self, tipo: str, descripcion: str, resultado: str) -> None:
        with self.cx:
            self.cx.execute(
                "INSERT INTO historial (tipo, descripcion, resultado) VALUES (?, ?, ?)",
                (tipo, descripcion[:500], resultado[:500]),
            )

    def listar_historial(self, filtro: str = "", tipo: str = "Todos") -> list[sqlite3.Row]:
        sql = "SELECT * FROM historial WHERE (descripcion LIKE ? OR resultado LIKE ?)"
        patron = f"%{filtro.strip()}%"
        parametros: list = [patron, patron]
        if tipo and tipo != "Todos":
            sql += " AND tipo = ?"
            parametros.append(tipo)
        sql += " ORDER BY id DESC LIMIT 1000"
        return self.cx.execute(sql, parametros).fetchall()

    def borrar_historial(self) -> None:
        with self.cx:
            self.cx.execute("DELETE FROM historial")

    # ======================================================================
    # Ajustes (tema, gastos fijos, etc.)
    # ======================================================================
    def leer_ajuste(self, clave: str, por_defecto: str = "") -> str:
        fila = self.cx.execute("SELECT valor FROM ajustes WHERE clave = ?", (clave,)).fetchone()
        return fila["valor"] if fila else por_defecto

    def guardar_ajuste(self, clave: str, valor: str) -> None:
        with self.cx:
            self.cx.execute(
                "INSERT INTO ajustes (clave, valor) VALUES (?, ?) "
                "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                (clave, valor),
            )
