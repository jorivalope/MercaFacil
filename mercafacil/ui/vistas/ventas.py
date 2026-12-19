"""
Punto de venta: buscar productos, armar el carrito, cobrar y calcular el cambio.
Al cobrar, el inventario se descuenta solo y se avisa si algo quedó con poco stock.
"""
from tkinter import messagebox

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica.formato import cantidad, pesos, porcentaje
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.logica.ventas import Item, calcular_totales
from mercafacil.ui.componentes import (Campo, Tabla, abrir_archivo, boton, fuente, p_cantidad, p_dinero,
                                       p_porcentaje, panel, toast)
from mercafacil.ui import imagenes
from mercafacil.ui.componentes import TAM_ICONO_TABLA
from mercafacil.ui.vistas.base import Vista

METODOS = ["Efectivo", "Tarjeta", "Nequi / Daviplata"]


class VistaVentas(Vista):
    titulo = "Vender"
    ayuda = ("Busca el producto, escribe la cantidad y presiona Enter (o doble clic). "
             "Cuando termines, escribe con cuánto paga el cliente y presiona Cobrar (F12).")

    def __init__(self, master, app):
        super().__init__(master, app)
        self.carrito: list[Item] = []
        self.grid_columnconfigure(0, weight=5, uniform="v")
        self.grid_columnconfigure(1, weight=4, uniform="v")
        self.grid_rowconfigure(0, weight=1)

        # ----------------------- Catálogo -----------------------
        izq = panel(self)
        izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        barra = ctk.CTkFrame(izq, fg_color="transparent")
        barra.pack(fill="x", padx=14, pady=(14, 6))
        ctk.CTkLabel(barra, text="1. Busca el producto", font=fuente(15, "bold")).pack(side="left")
        self.busqueda = ctk.CTkEntry(barra, placeholder_text="Buscar por nombre, código o categoría…", height=36,
                                     font=fuente(13))
        self.busqueda.pack(side="left", fill="x", expand=True, padx=(12, 0))
        self.busqueda.bind("<KeyRelease>", lambda _e: self.cargar_catalogo())
        self.busqueda.bind("<Return>", lambda _e: self._seleccionar_primero())
        self.busqueda.bind("<Down>", lambda _e: self._seleccionar_primero())

        self.catalogo = Tabla(izq, [("cod", "Código", 80, "w"), ("nom", "Producto", 220, "w"),
                                    ("pre", "Precio", 90, "e"), ("stk", "Disponible", 100, "e")],
                              altura=10, al_doble_clic=self.agregar, con_imagen=True)
        self.catalogo.pack(fill="both", expand=True, padx=14)

        fila = ctk.CTkFrame(izq, fg_color="transparent")
        fila.pack(fill="x", padx=14, pady=12)
        self.c_cantidad = Campo(fila, "Cantidad", p_cantidad(), "1", ancho=110, al_enter=self.agregar,
                                valor_inicial="1")
        self.c_cantidad.pack(side="left")
        boton(fila, "＋ Agregar al carrito", self.agregar, ancho=190).pack(side="left", padx=12, pady=(0, 14))

        # ----------------------- Carrito -----------------------
        der = panel(self)
        der.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        cab = ctk.CTkFrame(der, fg_color="transparent")
        cab.pack(fill="x", padx=14, pady=(14, 6))
        ctk.CTkLabel(cab, text="2. Carrito", font=fuente(15, "bold")).pack(side="left")
        boton(cab, "Vaciar", self.vaciar, "peligro", 80).pack(side="right")
        boton(cab, "Quitar producto", self.quitar, "secundario", 130).pack(side="right", padx=6)

        self.tabla_carrito = Tabla(der, [("nom", "Producto", 160, "w"), ("can", "Cant.", 50, "e"),
                                         ("pre", "Precio", 80, "e"), ("tot", "Total", 90, "e")],
                                   altura=5, al_doble_clic=self.quitar, con_imagen=True)
        self.tabla_carrito.pack(fill="both", expand=True, padx=14)

        pago = ctk.CTkFrame(der, fg_color="transparent")
        pago.pack(fill="x", padx=14, pady=(10, 0))
        pago.grid_columnconfigure((0, 1), weight=1)
        self.c_descuento = Campo(pago, "Descuento (%)", p_porcentaje("El descuento", 99, obligatorio=False),
                                 "0", ancho=120)
        self.c_descuento.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.c_descuento.entrada.bind("<KeyRelease>", self._al_escribir, add="+")
        self.c_recibido = Campo(pago, "Paga con ($)", p_dinero("El dinero recibido", permitir_cero=True,
                                                               obligatorio=False),
                                "Ej: 50.000", ancho=120, al_enter=self.cobrar)
        self.c_recibido.grid(row=0, column=1, sticky="ew", padx=(6, 0))
        self.c_recibido.entrada.bind("<KeyRelease>", self._al_escribir, add="+")

        ctk.CTkLabel(der, text="Medio de pago", font=fuente(13, "bold"), anchor="w").pack(fill="x", padx=14)
        self.metodo = ctk.CTkSegmentedButton(der, values=METODOS, command=self._cambiar_metodo,
                                             selected_color=cfg.VERDE, selected_hover_color=cfg.VERDE_HOVER,
                                             font=fuente(12, "bold"))
        self.metodo.set("Efectivo")
        self.metodo.pack(fill="x", padx=14, pady=(2, 8))

        totales = ctk.CTkFrame(der, fg_color=("#EEF7F1", "#18221D"), corner_radius=12)
        totales.pack(fill="x", padx=14)
        self.etq_detalle = ctk.CTkLabel(totales, text="", font=fuente(12), justify="right", anchor="e",
                                        text_color=cfg.GRIS_TEXTO)
        self.etq_detalle.pack(fill="x", padx=14, pady=(8, 0))
        self.etq_total = ctk.CTkLabel(totales, text="TOTAL  $ 0", font=fuente(28, "bold"),
                                      text_color=cfg.VERDE, anchor="e")
        self.etq_total.pack(fill="x", padx=14)
        self.etq_cambio = ctk.CTkLabel(totales, text="", font=fuente(15, "bold"), anchor="e")
        self.etq_cambio.pack(fill="x", padx=14, pady=(0, 8))

        self.btn_cobrar = boton(der, "✔  COBRAR  (F12)", self.cobrar, "acento", 200, height=48,
                                font=fuente(16, "bold"))
        self.btn_cobrar.pack(fill="x", padx=14, pady=14)
        self.app.bind("<F12>", lambda _e: self._cobrar_si_visible(), add="+")
        self._actualizar_totales()

    # ------------------------------------------------------------------
    def al_mostrar(self, **_):
        self.cargar_catalogo()
        self.busqueda.focus_set()

    def cargar_catalogo(self):
        filas = []
        for p in self.repo.listar_productos(self.busqueda.get()):
            en_carrito = sum(i.cantidad for i in self.carrito if i.producto_id == p["id"])
            disponible = p["stock"] - en_carrito
            tags = ["alerta"] if disponible <= p["stock_minimo"] else []
            filas.append((p["id"], [p["codigo"], p["nombre"], pesos(p["precio"]), cantidad(disponible)], tags,
                          imagenes.icono_tk(p, TAM_ICONO_TABLA)))
        self.catalogo.cargar(filas, "No encontré productos con esa búsqueda")

    def _seleccionar_primero(self):
        hijos = self.catalogo.tree.get_children()
        if hijos:
            self.catalogo.tree.selection_set(hijos[0])
            self.catalogo.tree.focus(hijos[0])
            self.catalogo.tree.focus_set()

    def agregar(self):
        iid = self.catalogo.seleccionado()
        if not iid:
            toast(self, "Primero selecciona un producto de la lista.", "aviso")
            return
        try:
            cant = self.c_cantidad.valor()
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        p = self.repo.obtener_producto(int(iid))
        if p is None:
            toast(self, "Ese producto ya no existe.", "error")
            self.cargar_catalogo()
            return
        ya = sum(i.cantidad for i in self.carrito if i.producto_id == p["id"])
        if ya + cant > p["stock"]:
            disponible = p["stock"] - ya
            toast(self, f"Solo quedan {cantidad(max(disponible, 0))} unidades de «{p['nombre']}».", "error")
            return
        existente = next((i for i in self.carrito if i.producto_id == p["id"]), None)
        if existente:
            existente.cantidad = round(existente.cantidad + cant, 3)
        else:
            self.carrito.append(Item(p["nombre"], cant, p["precio"], p["costo"], p["id"]))
        self.c_cantidad.poner("1")
        self._refrescar_carrito()
        self.cargar_catalogo()
        self.busqueda.focus_set()
        self.busqueda.select_range(0, "end")

    def quitar(self):
        iid = self.tabla_carrito.seleccionado()
        if iid is None:
            toast(self, "Selecciona en el carrito el producto que quieres quitar.", "aviso")
            return
        del self.carrito[int(iid)]
        self._refrescar_carrito()
        self.cargar_catalogo()

    def vaciar(self):
        if self.carrito and messagebox.askyesno("Vaciar carrito", "¿Quitar todos los productos del carrito?",
                                                parent=self):
            self._reiniciar()

    def _reiniciar(self):
        self.carrito.clear()
        self.c_descuento.limpiar()
        self.c_recibido.limpiar()
        self._refrescar_carrito()
        self.cargar_catalogo()

    def _refrescar_carrito(self):
        filas = []
        for n, i in enumerate(self.carrito):
            producto = self.repo.obtener_producto(i.producto_id) if i.producto_id is not None else None
            icono = imagenes.icono_tk(producto, TAM_ICONO_TABLA) if producto else None
            filas.append((n, [i.nombre, cantidad(i.cantidad), pesos(i.precio), pesos(i.subtotal)], [], icono))
        self.tabla_carrito.cargar(filas, "El carrito está vacío")
        self._actualizar_totales()

    def _cambiar_metodo(self, valor):
        efectivo = valor == "Efectivo"
        self.c_recibido.configurar_estado(efectivo)
        if not efectivo:
            self.c_recibido.limpiar_error()
        self._actualizar_totales()

    def _al_escribir(self, _evento=None):
        self._actualizar_totales()

    def _actualizar_totales(self):
        """Recalcula totales y cambio mientras el usuario escribe (sin mostrar errores en ventana)."""
        try:
            desc = self.c_descuento.parser(self.c_descuento.texto())
        except ErrorValidacion:
            desc = 0
        t = calcular_totales(self.carrito, desc)
        partes = [f"{cantidad(t.unidades)} unidades · Subtotal {pesos(t.subtotal)}"]
        if t.descuento:
            partes.append(f"Descuento {porcentaje(desc, 0)}: −{pesos(t.descuento)}")
        partes.append(f"IVA incluido: {pesos(t.iva)}")
        self.etq_detalle.configure(text="\n".join(partes))
        self.etq_total.configure(text=f"TOTAL  {pesos(t.total)}")

        if self.metodo.get() != "Efectivo" or not self.carrito:
            self.etq_cambio.configure(text="")
            return
        try:
            recibido = self.c_recibido.parser(self.c_recibido.texto())
        except ErrorValidacion:
            self.etq_cambio.configure(text="")
            return
        if not self.c_recibido.texto().strip():
            self.etq_cambio.configure(text="Escribe con cuánto paga el cliente", text_color=cfg.GRIS_TEXTO)
        elif recibido >= t.total:
            self.etq_cambio.configure(text=f"Cambio: {pesos(recibido - t.total)}", text_color=cfg.VERDE)
        else:
            self.etq_cambio.configure(text=f"Faltan {pesos(t.total - recibido)}", text_color=cfg.ROJO)

    def _cobrar_si_visible(self):
        if self.winfo_ismapped():
            self.cobrar()

    def cobrar(self):
        if not self.carrito:
            toast(self, "El carrito está vacío. Agrega productos antes de cobrar.", "aviso")
            return
        try:
            desc = self.c_descuento.valor()
            metodo = self.metodo.get()
            recibido = 0.0
            if metodo == "Efectivo":
                if not self.c_recibido.texto().strip():
                    self.c_recibido.marcar_error("Escribe con cuánto paga el cliente.")
                    self.c_recibido.entrada.focus_set()
                    raise ErrorValidacion("Escribe con cuánto dinero paga el cliente.")
                recibido = self.c_recibido.valor()
            venta_id = self.repo.registrar_venta(self.carrito, desc, metodo, recibido)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return

        venta, detalle = self.repo.obtener_venta(venta_id)
        nombres_vendidos = {i.producto_id for i in self.carrito}
        self._reiniciar()
        self.repo.registrar_historial("Venta", f"Venta #{venta_id} ({venta['metodo_pago']}, "
                                               f"{len(detalle)} producto(s))",
                                      f"Total {pesos(venta['total'])} · cambio {pesos(venta['cambio'])}")
        self.app.actualizar_alertas()

        bajos = [p["nombre"] for p in self.repo.productos_stock_bajo() if p["id"] in nombres_vendidos]
        mensaje = f"Venta #{venta_id} registrada por {pesos(venta['total'])}."
        if venta["metodo_pago"] == "Efectivo":
            mensaje += f"\n\nCambio para el cliente: {pesos(venta['cambio'])}"
        if bajos:
            mensaje += "\n\n⚠ Quedaron con poco inventario: " + ", ".join(bajos)
        mensaje += "\n\n¿Quieres generar el recibo para imprimir?"
        if messagebox.askyesno("Venta registrada", mensaje, parent=self):
            from mercafacil.reportes.pdf import pdf_recibo
            abrir_archivo(self, pdf_recibo(venta, detalle))
        toast(self, f"Venta #{venta_id} guardada. Inventario actualizado.", "ok")
        if bajos:
            self.after(3800, lambda: toast(self, f"Reponer pronto: {', '.join(bajos)}", "aviso", 5000))
        self.busqueda.focus_set()
