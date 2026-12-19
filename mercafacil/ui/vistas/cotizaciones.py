"""
Cotizaciones: el cliente pregunta "¿cuánto me sale todo esto?" (por ejemplo, el
mercado de un restaurante o los dulces de una fiesta) y se le entrega un PDF formal.
"""
from tkinter import messagebox

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica.formato import cantidad, pesos, porcentaje
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.logica.ventas import Item, calcular_totales
from mercafacil.reportes import excel
from mercafacil.ui.componentes import (pestanas, Campo, Tabla, abrir_archivo, boton, fuente, leer_campos, p_cantidad,
                                       p_dinero, p_documento, p_entero, p_porcentaje, p_telefono, p_texto, panel,
                                       toast)
from mercafacil.ui.vistas.base import Vista


class VistaCotizaciones(Vista):
    titulo = "Cotizaciones"
    ayuda = ("Arma una cotización con productos del inventario o con ítems libres, y entrégala al cliente en PDF. "
             "En «Guardadas» puedes volver a abrir las anteriores.")

    def __init__(self, master, app):
        super().__init__(master, app)
        self.items: list[Item] = []
        self.productos = {}
        self.pestanas = pestanas(self)
        self.pestanas.pack(fill="both", expand=True)
        self._crear_nueva(self.pestanas.add("Nueva cotización"))
        self._crear_guardadas(self.pestanas.add("Guardadas"))

    # ------------------------------------------------------------------
    def _crear_nueva(self, marco):
        marco.grid_columnconfigure(1, weight=1)
        marco.grid_rowconfigure(0, weight=1)

        izq = panel(marco)
        izq.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        cont = ctk.CTkScrollableFrame(izq, fg_color="transparent", width=300)
        cont.pack(fill="both", expand=True, padx=6, pady=6)
        ctk.CTkLabel(cont, text="Datos del cliente", font=fuente(15, "bold"), anchor="w").pack(fill="x", padx=8)
        self.c_cliente = Campo(cont, "Nombre o empresa *", p_texto("El nombre del cliente", largo=60),
                               "Ej: Restaurante El Sazón")
        self.c_doc = Campo(cont, "CC / NIT", p_documento(), "Opcional")
        self.c_tel = Campo(cont, "Teléfono", p_telefono(), "Opcional")
        for c in (self.c_cliente, self.c_doc, self.c_tel):
            c.pack(fill="x", padx=8, pady=2)

        ctk.CTkLabel(cont, text="Agregar producto del inventario", font=fuente(15, "bold"),
                     anchor="w").pack(fill="x", padx=8, pady=(12, 2))
        self.combo = ctk.CTkComboBox(cont, values=[""], height=36, font=fuente(13), command=lambda _v: None)
        self.combo.pack(fill="x", padx=8)
        fila = ctk.CTkFrame(cont, fg_color="transparent")
        fila.pack(fill="x", padx=8, pady=4)
        self.c_cant = Campo(fila, "Cantidad", p_cantidad(), "1", ancho=90, valor_inicial="1",
                            al_enter=self.agregar_producto)
        self.c_cant.pack(side="left")
        boton(fila, "＋ Agregar", self.agregar_producto, ancho=110).pack(side="left", padx=8, pady=(0, 14))

        ctk.CTkLabel(cont, text="…o un ítem libre (no está en inventario)", font=fuente(13, "bold"),
                     anchor="w").pack(fill="x", padx=8, pady=(10, 2))
        self.c_libre = Campo(cont, "Descripción", p_texto("La descripción", largo=60), "Ej: Domicilio")
        self.c_libre_precio = Campo(cont, "Precio unitario con IVA ($)", p_dinero("El precio"), "Ej: 5.000")
        self.c_libre_cant = Campo(cont, "Cantidad", p_cantidad(), "1", valor_inicial="1")
        for c in (self.c_libre, self.c_libre_precio, self.c_libre_cant):
            c.pack(fill="x", padx=8, pady=2)
        boton(cont, "＋ Agregar ítem libre", self.agregar_libre, "secundario", 180).pack(anchor="w", padx=8, pady=6)

        der = panel(marco)
        der.grid(row=0, column=1, sticky="nsew")
        cab = ctk.CTkFrame(der, fg_color="transparent")
        cab.pack(fill="x", padx=14, pady=(14, 6))
        ctk.CTkLabel(cab, text="Productos cotizados", font=fuente(15, "bold")).pack(side="left")
        boton(cab, "Quitar", self.quitar, "secundario", 90).pack(side="right")
        self.tabla = Tabla(der, [("n", "Descripción", 220, "w"), ("c", "Cant.", 60, "e"),
                                 ("p", "Valor unit.", 100, "e"), ("t", "Total", 110, "e")],
                           altura=8, al_doble_clic=self.quitar)
        self.tabla.pack(fill="both", expand=True, padx=14)

        opciones = ctk.CTkFrame(der, fg_color="transparent")
        opciones.pack(fill="x", padx=14, pady=8)
        self.c_desc = Campo(opciones, "Descuento (%)", p_porcentaje("El descuento", 99, obligatorio=False), "0",
                            ancho=110)
        self.c_desc.pack(side="left")
        self.c_desc.entrada.bind("<KeyRelease>", lambda _e: self._actualizar_totales(), add="+")
        self.c_validez = Campo(opciones, "Válida por (días)", p_entero("La validez", 1, 365),
                               valor_inicial=str(cfg.DIAS_VALIDEZ_COTIZACION), ancho=110)
        self.c_validez.pack(side="left", padx=12)
        totales = ctk.CTkFrame(opciones, fg_color="transparent")
        totales.pack(side="right")
        self.etq_totales = ctk.CTkLabel(totales, text="", font=fuente(12), justify="right", anchor="e",
                                        text_color=cfg.GRIS_TEXTO)
        self.etq_totales.pack(anchor="e")
        self.etq_total = ctk.CTkLabel(totales, text="", font=fuente(24, "bold"), text_color=cfg.VERDE, anchor="e")
        self.etq_total.pack(anchor="e")

        botones = ctk.CTkFrame(der, fg_color="transparent")
        botones.pack(fill="x", padx=14, pady=(0, 14))
        boton(botones, "⎙  Guardar y generar PDF", self.guardar, "acento", 220).pack(side="right")
        boton(botones, "Nueva (limpiar)", self.limpiar, "secundario", 140).pack(side="right", padx=8)
        self._actualizar_totales()

    def al_mostrar(self, **_):
        self.productos = {p["nombre"]: p for p in self.repo.listar_productos()}
        nombres = list(self.productos) or [""]
        self.combo.configure(values=nombres)
        if self.combo.get() not in self.productos:
            self.combo.set("")
        self.cargar_guardadas()

    def _buscar_producto(self, texto: str):
        texto = texto.strip().lower()
        if not texto:
            raise ErrorValidacion("Escribe o elige un producto de la lista.")
        exacto = [p for n, p in self.productos.items() if n.lower() == texto]
        if exacto:
            return exacto[0]
        parecidos = [p for n, p in self.productos.items() if texto in n.lower()]
        if len(parecidos) == 1:
            return parecidos[0]
        if not parecidos:
            raise ErrorValidacion(f"No encontré «{texto}» en el inventario. Usa un ítem libre.")
        raise ErrorValidacion(f"Hay {len(parecidos)} productos que coinciden con «{texto}». Elige uno de la lista.")

    def agregar_producto(self):
        try:
            p = self._buscar_producto(self.combo.get())
            cant = self.c_cant.valor()
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        self.items.append(Item(p["nombre"], cant, p["precio"], p["costo"], p["id"]))
        self.c_cant.poner("1")
        self._refrescar()

    def agregar_libre(self):
        try:
            nombre, precio, cant = leer_campos(self.c_libre, self.c_libre_precio, self.c_libre_cant)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        self.items.append(Item(nombre, cant, precio))
        for c in (self.c_libre, self.c_libre_precio):
            c.limpiar()
        self.c_libre_cant.poner("1")
        self._refrescar()

    def quitar(self):
        iid = self.tabla.seleccionado()
        if iid is None:
            toast(self, "Selecciona el ítem que quieres quitar.", "aviso")
            return
        del self.items[int(iid)]
        self._refrescar()

    def _refrescar(self):
        self.tabla.cargar([(n, [i.nombre, cantidad(i.cantidad), pesos(i.precio), pesos(i.subtotal)], [])
                           for n, i in enumerate(self.items)], "Agrega productos desde el panel de la izquierda")
        self._actualizar_totales()

    def _actualizar_totales(self):
        try:
            desc = self.c_desc.parser(self.c_desc.texto())
        except ErrorValidacion:
            desc = 0
        t = calcular_totales(self.items, desc)
        texto = f"Subtotal {pesos(t.subtotal)}\n"
        if t.descuento:
            texto += f"Descuento {porcentaje(desc, 0)}: −{pesos(t.descuento)}\n"
        texto += f"IVA incluido {pesos(t.iva)}"
        self.etq_totales.configure(text=texto)
        self.etq_total.configure(text=f"TOTAL  {pesos(t.total)}")

    def limpiar(self):
        if self.items and not messagebox.askyesno("Nueva cotización", "¿Borrar la cotización actual?", parent=self):
            return
        self.items.clear()
        for c in (self.c_cliente, self.c_doc, self.c_tel, self.c_desc):
            c.limpiar()
        self._refrescar()

    def guardar(self):
        try:
            cliente, doc, tel, desc, validez = leer_campos(self.c_cliente, self.c_doc, self.c_tel, self.c_desc,
                                                           self.c_validez)
            if not self.items:
                raise ErrorValidacion("Agrega al menos un producto a la cotización.")
            cot_id = self.repo.guardar_cotizacion(cliente, doc, tel, self.items, desc, validez)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        total = calcular_totales(self.items, desc).total
        self.repo.registrar_historial("Cotización", f"Cotización #{cot_id:05d} para {cliente}", f"Total {pesos(total)}")
        self.items.clear()
        for c in (self.c_cliente, self.c_doc, self.c_tel, self.c_desc):
            c.limpiar()
        self._refrescar()
        self.cargar_guardadas()
        self._abrir_pdf(cot_id)
        toast(self, f"Cotización #{cot_id:05d} guardada.", "ok")

    def _abrir_pdf(self, cot_id: int):
        from mercafacil.reportes.pdf import pdf_cotizacion
        cot, items = self.repo.obtener_cotizacion(cot_id)
        if cot:
            abrir_archivo(self, pdf_cotizacion(cot, items))

    # ------------------------------------------------------------------
    def _crear_guardadas(self, marco):
        barra = ctk.CTkFrame(marco, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 8))
        self.busqueda = ctk.CTkEntry(barra, placeholder_text="Buscar por cliente, documento o número…", width=320,
                                     height=38, font=fuente(13))
        self.busqueda.pack(side="left")
        self.busqueda.bind("<KeyRelease>", lambda _e: self.cargar_guardadas())
        boton(barra, "⤓ Excel", self.exportar, "secundario", 90).pack(side="right")
        boton(barra, "⎙ Abrir PDF", self.abrir_seleccionada, "acento", 120).pack(side="right", padx=6)
        self.tabla_guardadas = Tabla(marco, [("n", "N.º", 70, "w"), ("f", "Fecha", 140, "w"),
                                             ("c", "Cliente", 240, "w"), ("d", "Documento", 120, "w"),
                                             ("t", "Total", 120, "e")], altura=14,
                                     al_doble_clic=self.abrir_seleccionada)
        self.tabla_guardadas.pack(fill="both", expand=True)

    def cargar_guardadas(self):
        self.tabla_guardadas.cargar(
            [(c["id"], [f"{c['id']:05d}", c["fecha"][:16], c["cliente"], c["documento"] or "—", pesos(c["total"])], [])
             for c in self.repo.listar_cotizaciones(self.busqueda.get())], "No hay cotizaciones guardadas")

    def abrir_seleccionada(self):
        iid = self.tabla_guardadas.seleccionado()
        if not iid:
            toast(self, "Selecciona una cotización de la lista.", "aviso")
            return
        self._abrir_pdf(int(iid))

    def exportar(self):
        cots = self.repo.listar_cotizaciones(self.busqueda.get())
        if not cots:
            toast(self, "No hay cotizaciones para exportar.", "aviso")
            return
        ruta = excel.exportar_tabla(
            "Cotizaciones", "Cotizaciones",
            ["N.º", "Fecha", "Cliente", "Documento", "Teléfono", "Descuento", "Base", "IVA", "Total"],
            [[c["id"], c["fecha"], c["cliente"], c["documento"], c["telefono"], c["descuento"], c["base"], c["iva"],
              c["total"]] for c in cots],
            [excel.NUMERO, excel.TEXTO, excel.TEXTO, excel.TEXTO, excel.TEXTO] + [excel.PESOS] * 4,
            totales={8: "suma"})
        abrir_archivo(self, ruta)
