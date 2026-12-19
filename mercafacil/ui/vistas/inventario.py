"""
Inventario: lista de productos con alertas de stock bajo, creación, edición,
entradas de mercancía y exportación a Excel.
"""
import math
from tkinter import filedialog, messagebox

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica.formato import cantidad, numero, pesos, porcentaje
from mercafacil.logica.precios import analizar_precio_existente, calcular_precio_venta
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.reportes import excel
from mercafacil.ui.componentes import (Campo, Tabla, abrir_archivo, boton, fuente, leer_campos, p_cantidad,
                                       p_dinero, p_texto, panel, toast)
from mercafacil.ui import imagenes
from mercafacil.ui.componentes import TAM_ICONO_TABLA
from mercafacil.ui.vistas.base import Vista


class VistaInventario(Vista):
    titulo = "Inventario"
    ayuda = ("Los productos en rojo tienen poco stock. Doble clic para editar un producto. "
             "Usa «Agregar stock» cuando llegue mercancía del proveedor.")

    def __init__(self, master, app):
        super().__init__(master, app)
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 10))
        self.busqueda = ctk.CTkEntry(barra, placeholder_text="Buscar producto, código o categoría…", width=280,
                                     height=38, font=fuente(13))
        self.busqueda.pack(side="left")
        self.busqueda.bind("<KeyRelease>", lambda _e: self.cargar())
        self.solo_bajo = ctk.CTkCheckBox(barra, text="Solo stock bajo", command=self.cargar, font=fuente(13),
                                         fg_color=cfg.ROJO, hover_color=cfg.ROJO_HOVER)
        self.solo_bajo.pack(side="left", padx=14)
        boton(barra, "⤓ Excel", self.exportar, "secundario", 90).pack(side="right")
        boton(barra, "Eliminar", self.eliminar, "peligro", 90).pack(side="right", padx=6)
        boton(barra, "＋ Agregar stock", self.agregar_stock, "acento", 140).pack(side="right")
        boton(barra, "✎ Editar", self.editar, "secundario", 90).pack(side="right", padx=6)
        boton(barra, "＋ Nuevo producto", self.nuevo, ancho=150).pack(side="right")

        self.tabla = Tabla(self, [("cod", "Código", 80, "w"), ("nom", "Producto", 220, "w"),
                                  ("cat", "Categoría", 110, "w"), ("cos", "Costo", 90, "e"),
                                  ("pre", "Precio (IVA incl.)", 120, "e"), ("mar", "Margen", 70, "e"),
                                  ("stk", "Stock", 70, "e"), ("min", "Mínimo", 70, "e"),
                                  ("est", "Estado", 100, "center")],
                           altura=12, al_doble_clic=self.editar, con_imagen=True)
        self.tabla.pack(fill="both", expand=True)

        resumen = panel(self)
        resumen.pack(fill="x", pady=(10, 0))
        self.etq_resumen = ctk.CTkLabel(resumen, text="", font=fuente(13), anchor="w", justify="left")
        self.etq_resumen.pack(fill="x", padx=16, pady=10)

    def al_mostrar(self, solo_bajo: bool = False, **_):
        if solo_bajo:
            self.solo_bajo.select()
        self.cargar()

    def cargar(self):
        productos = self.repo.listar_productos(self.busqueda.get(), bool(self.solo_bajo.get()))
        filas = []
        for p in productos:
            margen = analizar_precio_existente(p["costo"], p["precio"], cfg.IVA).margen
            bajo = p["stock"] <= p["stock_minimo"]
            estado = "Agotado" if p["stock"] == 0 else "⚠ Reponer" if bajo else "✔ OK"
            filas.append((p["id"], [p["codigo"], p["nombre"], p["categoria"], pesos(p["costo"]),
                                    pesos(p["precio"]), porcentaje(margen, 0), cantidad(p["stock"]),
                                    cantidad(p["stock_minimo"]), estado],
                          ["alerta"] if bajo else [], imagenes.icono_tk(p, TAM_ICONO_TABLA)))
        self.tabla.cargar(filas, "No hay productos que coincidan con la búsqueda")
        costo, venta = self.repo.valor_inventario()
        bajos = len(self.repo.productos_stock_bajo())
        self.etq_resumen.configure(
            text=f"{len(filas)} producto(s) en la lista   ·   Inventario valorado al costo: {pesos(costo)}   ·   "
                 f"A precio de venta: {pesos(venta)}   ·   ⚠ {bajos} por reponer")
        self.app.actualizar_alertas()

    def _producto_seleccionado(self):
        iid = self.tabla.seleccionado()
        if not iid:
            toast(self, "Primero selecciona un producto de la tabla.", "aviso")
            return None
        return self.repo.obtener_producto(int(iid))

    def nuevo(self):
        DialogoProducto(self, None)

    def editar(self):
        p = self._producto_seleccionado()
        if p:
            DialogoProducto(self, p)

    def agregar_stock(self):
        p = self._producto_seleccionado()
        if not p:
            return
        dialogo = ctk.CTkInputDialog(title="Agregar stock",
                                     text=f"¿Cuántas unidades de «{p['nombre']}» llegaron?\n"
                                          f"Stock actual: {cantidad(p['stock'])}")
        texto = dialogo.get_input()
        if texto is None:
            return
        try:
            cant = p_cantidad("La cantidad")(texto)
            self.repo.agregar_stock(p["id"], cant)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        self.repo.registrar_historial("Inventario", f"Entrada de {cantidad(cant)} × {p['nombre']}",
                                      f"Nuevo stock: {cantidad(p['stock'] + cant)}")
        toast(self, f"Se agregaron {cantidad(cant)} unidades de {p['nombre']}.", "ok")
        self.cargar()

    def eliminar(self):
        p = self._producto_seleccionado()
        if p and messagebox.askyesno(
                "Eliminar producto",
                f"¿Eliminar «{p['nombre']}» del inventario?\nLas ventas anteriores se conservan.",
                icon="warning", parent=self):
            self.repo.eliminar_producto(p["id"])
            toast(self, f"«{p['nombre']}» fue eliminado.", "info")
            self.cargar()

    def exportar(self):
        productos = self.repo.listar_productos(self.busqueda.get(), bool(self.solo_bajo.get()))
        if not productos:
            toast(self, "No hay productos para exportar.", "aviso")
            return
        filas = [[p["codigo"], p["nombre"], p["categoria"], p["costo"], p["precio"],
                  analizar_precio_existente(p["costo"], p["precio"], cfg.IVA).margen,
                  p["stock"], p["stock_minimo"], p["stock"] * p["costo"],
                  "Reponer" if p["stock"] <= p["stock_minimo"] else "OK"] for p in productos]
        ruta = excel.exportar_tabla(
            "Inventario", "Inventario",
            ["Código", "Producto", "Categoría", "Costo", "Precio venta", "Margen", "Stock", "Stock mínimo",
             "Valor al costo", "Estado"], filas,
            [excel.TEXTO, excel.TEXTO, excel.TEXTO, excel.PESOS, excel.PESOS, excel.PORCENTAJE, excel.NUMERO,
             excel.NUMERO, excel.PESOS, excel.TEXTO], totales={8: "suma"})
        toast(self, "Inventario exportado a Excel.", "ok")
        abrir_archivo(self, ruta)


class DialogoProducto(ctk.CTkToplevel):
    """Ventana para crear o editar un producto, con sugerencia automática de precio."""

    def __init__(self, vista: VistaInventario, producto):
        super().__init__(vista)
        self.vista = vista
        self.producto = producto
        self.title("Editar producto" if producto else "Nuevo producto")
        self.geometry("520x740")
        self.resizable(False, True)
        self.transient(vista.winfo_toplevel())
        self.after(150, self._hacer_modal)

        # Imagen del producto: vista previa + elegir / quitar foto
        self._imagen_nueva = None      # ruta de la foto elegida, se guarda al presionar Guardar
        self._quitar_imagen = False
        foto = ctk.CTkFrame(self, fg_color=("#EEF7F1", "#18221D"), corner_radius=12)
        foto.pack(fill="x", padx=22, pady=(14, 0))
        self.vista_previa = ctk.CTkLabel(foto, text="", width=96, height=96)
        self.vista_previa.pack(side="left", padx=12, pady=10)
        lado = ctk.CTkFrame(foto, fg_color="transparent")
        lado.pack(side="left", fill="both", expand=True, pady=10)
        ctk.CTkLabel(lado, text="Imagen del producto", font=fuente(13, "bold"), anchor="w").pack(fill="x")
        self.etq_foto = ctk.CTkLabel(lado, text="", font=fuente(11), text_color=cfg.GRIS_TEXTO, anchor="w",
                                     justify="left", wraplength=300)
        self.etq_foto.pack(fill="x")
        botones_foto = ctk.CTkFrame(lado, fg_color="transparent")
        botones_foto.pack(fill="x", pady=(6, 0))
        boton(botones_foto, "Elegir foto…", self._elegir_foto, "secundario", 120, height=32).pack(side="left")
        self.btn_quitar_foto = boton(botones_foto, "Quitar foto", self._quitar_foto, "secundario", 110, height=32)
        self.btn_quitar_foto.pack(side="left", padx=8)

        cont = ctk.CTkScrollableFrame(self, fg_color="transparent")
        cont.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        cont.grid_columnconfigure((0, 1), weight=1)

        self.c_codigo = Campo(cont, "Código *", p_texto("El código", largo=20), "Ej: 7701020", ancho=200)
        self.c_nombre = Campo(cont, "Nombre del producto *", p_texto("El nombre", largo=60),
                              "Ej: Arroz Diana 500 g", ancho=200)
        self.c_codigo.grid(row=0, column=0, sticky="ew", padx=6, pady=4)
        self.c_nombre.grid(row=0, column=1, sticky="ew", padx=6, pady=4)

        ctk.CTkLabel(cont, text="Categoría *", font=fuente(13, "bold"), anchor="w").grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=6)
        categorias = vista.repo.categorias() or ["General"]
        self.categoria = ctk.CTkComboBox(cont, values=categorias, height=36, font=fuente(13))
        self.categoria.set(categorias[0])
        self.categoria.grid(row=2, column=0, columnspan=2, sticky="ew", padx=6, pady=(2, 8))

        self.c_costo = Campo(cont, "Costo unitario ($) *", p_dinero("El costo"), "Ej: 2.000", ancho=200)
        self.c_precio = Campo(cont, "Precio de venta con IVA ($) *", p_dinero("El precio"), "Ej: 2.900",
                              ancho=200)
        self.c_costo.grid(row=3, column=0, sticky="ew", padx=6, pady=4)
        self.c_precio.grid(row=3, column=1, sticky="ew", padx=6, pady=4)
        for c in (self.c_costo, self.c_precio):
            c.entrada.bind("<KeyRelease>", lambda _e: self._mostrar_margen(), add="+")

        sugerencia = ctk.CTkFrame(cont, fg_color=("#EEF7F1", "#18221D"), corner_radius=10)
        sugerencia.grid(row=4, column=0, columnspan=2, sticky="ew", padx=6, pady=6)
        self.etq_margen = ctk.CTkLabel(sugerencia, text="Escribe costo y precio para ver el margen.",
                                       font=fuente(12), anchor="w", justify="left", wraplength=440)
        self.etq_margen.pack(fill="x", padx=12, pady=(8, 2))
        boton(sugerencia, "Sugerir precio (margen 30 %, redondeado a $50)", self._sugerir, "secundario",
              340, height=32).pack(anchor="w", padx=12, pady=(0, 10))

        self.c_stock = Campo(cont, "Stock actual *", lambda t: p_dinero("El stock", True)(t), "Ej: 20", ancho=200)
        self.c_minimo = Campo(cont, "Stock mínimo (alerta) *", lambda t: p_dinero("El stock mínimo", True)(t),
                              "Ej: 5", "Avisa cuando queden estas unidades o menos.", ancho=200)
        self.c_stock.grid(row=5, column=0, sticky="ew", padx=6, pady=4)
        self.c_minimo.grid(row=5, column=1, sticky="ew", padx=6, pady=4)

        self.etq_error = ctk.CTkLabel(self, text="", text_color=cfg.ROJO, font=fuente(12, "bold"),
                                      wraplength=470)
        self.etq_error.pack(fill="x", padx=20)
        botones = ctk.CTkFrame(self, fg_color="transparent")
        botones.pack(fill="x", padx=20, pady=14)
        boton(botones, "Guardar", self.guardar, ancho=140).pack(side="right")
        boton(botones, "Cancelar", self.destroy, "secundario", 110).pack(side="right", padx=8)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self.guardar())

        if producto:
            self.c_codigo.poner(producto["codigo"])
            self.c_nombre.poner(producto["nombre"])
            self.categoria.set(producto["categoria"])
            self.c_costo.poner(numero(producto["costo"], 0 if float(producto["costo"]).is_integer() else 2))
            self.c_precio.poner(numero(producto["precio"], 0 if float(producto["precio"]).is_integer() else 2))
            self.c_stock.poner(cantidad(producto["stock"]))
            self.c_minimo.poner(cantidad(producto["stock_minimo"]))
            self._mostrar_margen()
        else:
            self.c_minimo.poner("5")
        # La vista previa con iniciales se actualiza mientras se escribe el nombre o se cambia la categoría.
        self.c_nombre.entrada.bind("<KeyRelease>", lambda _e: self._previa_si_no_hay_foto(), add="+")
        self.categoria.configure(command=lambda _v: self._previa_si_no_hay_foto())
        self._actualizar_vista_previa()
        self.after(200, self.c_codigo.entrada.focus_set)

    def _previa_si_no_hay_foto(self):
        if not self._imagen_nueva:
            self._actualizar_vista_previa()

    # ------------------------------------------------------------------
    # Imagen
    # ------------------------------------------------------------------
    def _producto_para_imagen(self) -> dict:
        """Datos actuales del formulario, para dibujar la vista previa."""
        imagen_actual = self.producto["imagen"] if self.producto and not self._quitar_imagen else ""
        return {"codigo": self.c_codigo.texto().strip() or (self.producto["codigo"] if self.producto else ""),
                "nombre": self.c_nombre.texto().strip() or "Nuevo producto",
                "categoria": self.categoria.get() or "General", "imagen": imagen_actual}

    def _actualizar_vista_previa(self):
        if self._imagen_nueva:
            try:
                imagen = imagenes.validar_archivo(self._imagen_nueva)
            except ErrorValidacion:
                imagen = imagenes.icono_iniciales("?", "General")
            texto = "Foto nueva: se guardará al presionar Guardar."
        else:
            datos = self._producto_para_imagen()
            imagen = imagenes.imagen_producto(datos, 96)
            if imagenes.tiene_foto_propia(datos):
                texto = "Foto elegida por ti."
            elif (cfg.ruta_recurso(f"assets/productos/{datos['codigo']}.png")).exists():
                texto = "Ícono incluido en el programa. Puedes cambiarlo por una foto propia."
            else:
                texto = "Ícono automático con las iniciales. Elige una foto para cambiarlo."
        self._ctk_imagen = ctk.CTkImage(imagen, imagen, (88, 88))   # referencia para que no se borre
        self.vista_previa.configure(image=self._ctk_imagen)
        self.etq_foto.configure(text=texto)
        # "Quitar foto" solo tiene sentido si hay una foto propia (nueva o guardada)
        hay_foto = bool(self._imagen_nueva) or imagenes.tiene_foto_propia(self._producto_para_imagen())
        self.btn_quitar_foto.configure(state="normal" if hay_foto else "disabled")

    def _elegir_foto(self):
        ruta = filedialog.askopenfilename(parent=self, title="Elegir foto del producto",
                                          filetypes=imagenes.EXTENSIONES)
        if not ruta:
            return
        try:
            imagenes.validar_archivo(ruta)
        except ErrorValidacion as e:
            self.etq_error.configure(text="⚠ " + str(e))
            return
        self.etq_error.configure(text="")
        self._imagen_nueva = ruta
        self._quitar_imagen = False
        self._actualizar_vista_previa()

    def _quitar_foto(self):
        self._imagen_nueva = None
        self._quitar_imagen = True
        self._actualizar_vista_previa()

    def _hacer_modal(self):
        if self.winfo_exists():
            self.grab_set()
            self.lift()
            self.focus_force()

    def _mostrar_margen(self):
        try:
            costo = self.c_costo.parser(self.c_costo.texto())
            precio = self.c_precio.parser(self.c_precio.texto())
            a = analizar_precio_existente(costo, precio, cfg.IVA)
        except ErrorValidacion:
            self.etq_margen.configure(text="Escribe costo y precio para ver el margen.", text_color=cfg.GRIS_TEXTO)
            return
        if a.ganancia <= 0:
            self.etq_margen.configure(text=f"⚠ Con ese precio pierdes {pesos(-a.ganancia)} por unidad "
                                           f"(sin IVA recibes {pesos(a.base)}).", text_color=cfg.ROJO)
        else:
            self.etq_margen.configure(text=f"Ganancia por unidad: {pesos(a.ganancia)}  ·  Margen "
                                           f"{porcentaje(a.margen)}  ·  IVA incluido {pesos(a.iva_valor)}",
                                      text_color=cfg.VERDE)

    def _sugerir(self):
        try:
            costo = self.c_costo.valor()
        except ErrorValidacion:
            return
        r = calcular_precio_venta(costo, 0.30, "margen", 0, cfg.IVA, 50)
        self.c_precio.poner(numero(r.precio_final, 0))
        self._mostrar_margen()

    def guardar(self):
        try:
            codigo, nombre, costo, precio, stock, minimo = leer_campos(
                self.c_codigo, self.c_nombre, self.c_costo, self.c_precio, self.c_stock, self.c_minimo)
            categoria = p_texto("La categoría", largo=30)(self.categoria.get())
            if not math.isclose(stock, round(stock, 3)):
                raise ErrorValidacion("El stock admite máximo 3 decimales.")
            if precio / (1 + cfg.IVA) <= costo:
                raise ErrorValidacion("El precio de venta (sin IVA) debe ser mayor que el costo. "
                                      "Usa «Sugerir precio» si no sabes cuánto cobrar.")
            producto_id = self.vista.repo.guardar_producto(codigo, nombre, categoria, costo, precio, stock, minimo,
                                                           self.producto["id"] if self.producto else None)
        except ErrorValidacion as e:
            self.etq_error.configure(text="⚠ " + str(e))
            return
        try:
            if self._imagen_nueva:
                self.vista.repo.cambiar_imagen(producto_id,
                                               imagenes.guardar_imagen_usuario(self._imagen_nueva, producto_id))
            elif self._quitar_imagen:
                self.vista.repo.cambiar_imagen(producto_id, "")
        except (ErrorValidacion, OSError) as e:
            toast(self.vista, f"El producto se guardó, pero no la foto: {e}", "aviso", 6000)
            self.vista.cargar()
            self.destroy()
            return
        toast(self.vista, f"Producto «{nombre}» guardado.", "ok")
        self.vista.cargar()
        self.destroy()
