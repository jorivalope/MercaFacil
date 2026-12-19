"""
Calculadora de precios:
  1. Precio de venta: a partir del costo, margen o markup, descuento e IVA.
  2. ¿Cuánto gano?: análisis inverso de un precio que ya existe.
"""
import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica.formato import pesos, porcentaje
from mercafacil.logica.precios import (MODO_MARGEN, MODO_MARKUP, analizar_precio_existente,
                                       calcular_precio_venta)
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.ui.componentes import (pestanas, Campo, PanelResultado, boton, fuente, leer_campos, p_dinero,
                                       p_porcentaje, p_texto, panel, titulo_seccion, toast)
from mercafacil.ui.vistas.base import Vista

EXPLICACION = {
    MODO_MARGEN: "Margen: el % de ganancia queda DENTRO del precio. Con costo $1.000 y 30 % → precio $1.429 "
                 "(de cada venta, el 30 % es ganancia).",
    MODO_MARKUP: "Markup: el % se SUMA encima del costo. Con costo $1.000 y 30 % → precio $1.300 "
                 "(la ganancia es el 30 % del costo, no del precio).",
}
REDONDEOS = {"Sin redondear": 0, "A $50": 50, "A $100": 100, "A $500": 500, "A $1.000": 1000}


class VistaPrecios(Vista):
    titulo = "Calcular precio de venta"
    ayuda = "Escribe el costo y el % de ganancia; el programa suma el IVA del 19 % y te muestra el desglose."

    def __init__(self, master, app):
        super().__init__(master, app)
        pestañas = pestanas(self)
        pestañas.pack(fill="both", expand=True)
        self._crear_pestana_precio(pestañas.add("Precio de venta"))
        self._crear_pestana_analisis(pestañas.add("¿Cuánto gano con mi precio?"))

    # ------------------------------------------------------------------
    # Pestaña 1: precio de venta
    # ------------------------------------------------------------------
    def _crear_pestana_precio(self, marco):
        marco.grid_columnconfigure(1, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        form = panel(marco)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        cont = ctk.CTkScrollableFrame(form, fg_color="transparent", width=320)
        cont.pack(fill="both", expand=True, padx=8, pady=8)

        titulo_seccion(cont, "Datos del producto").pack(fill="x", padx=8, pady=(4, 10))
        self.c_nombre = Campo(cont, "Producto (opcional)", p_texto("El nombre", obligatorio=False),
                              "Ej: Arroz 500 g", al_enter=self.calcular)
        self.c_costo = Campo(cont, "Costo unitario ($) *", p_dinero("El costo"), "Ej: 2.500",
                             "Lo que te cobra el proveedor por unidad.", al_enter=self.calcular)
        for c in (self.c_nombre, self.c_costo):
            c.pack(fill="x", padx=8, pady=4)

        ctk.CTkLabel(cont, text="¿Cómo quieres calcular la ganancia?", font=fuente(13, "bold"),
                     anchor="w").pack(fill="x", padx=8, pady=(8, 2))
        self.modo = ctk.CTkSegmentedButton(cont, values=["Margen", "Markup"], command=self._cambiar_modo,
                                           selected_color=cfg.VERDE, selected_hover_color=cfg.VERDE_HOVER,
                                           font=fuente(13, "bold"), height=34)
        self.modo.set("Margen")
        self.modo.pack(fill="x", padx=8)
        self.explicacion = ctk.CTkLabel(cont, text=EXPLICACION[MODO_MARGEN], font=fuente(11),
                                        text_color=cfg.GRIS_TEXTO, justify="left", wraplength=290, anchor="w")
        self.explicacion.pack(fill="x", padx=8, pady=(2, 4))

        self.c_porcentaje = Campo(cont, "Porcentaje de ganancia (%) *",
                                  p_porcentaje("El margen", maximo=100, permitir_maximo=False),
                                  "Ej: 30", "En tiendas de barrio suele estar entre 15 % y 35 %.",
                                  al_enter=self.calcular)
        self.c_descuento = Campo(cont, "Descuento (%)", p_porcentaje("El descuento", 99, obligatorio=False),
                                 "0", "Opcional. Se aplica antes del IVA.", al_enter=self.calcular)
        for c in (self.c_porcentaje, self.c_descuento):
            c.pack(fill="x", padx=8, pady=4)

        ctk.CTkLabel(cont, text="Redondear precio final", font=fuente(13, "bold"), anchor="w").pack(
            fill="x", padx=8, pady=(6, 2))
        self.redondeo = ctk.CTkOptionMenu(cont, values=list(REDONDEOS), fg_color=cfg.VERDE,
                                          button_color=cfg.VERDE_HOVER, font=fuente(13))
        self.redondeo.set("A $50")
        self.redondeo.pack(fill="x", padx=8)
        ctk.CTkLabel(cont, text="Las tiendas no manejan precios como $3.217: se sube al múltiplo elegido.",
                     font=fuente(11), text_color=cfg.GRIS_TEXTO, wraplength=290, justify="left",
                     anchor="w").pack(fill="x", padx=8)

        botones = ctk.CTkFrame(cont, fg_color="transparent")
        botones.pack(fill="x", padx=8, pady=14)
        boton(botones, "Calcular  ⏎", self.calcular, ancho=150).pack(side="left")
        boton(botones, "Limpiar", self.limpiar, "secundario", 100).pack(side="left", padx=8)

        # Resultado + barra de composición del precio
        der = ctk.CTkFrame(marco, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew")
        self.resultado = PanelResultado(der, "Precio de venta")
        self.resultado.pack(fill="both", expand=True)
        self.barra = ctk.CTkFrame(der, fg_color=cfg.FONDO_PANEL, corner_radius=14, border_width=1,
                                  border_color=cfg.BORDE, height=86)
        self.barra.pack(fill="x", pady=(12, 0))
        self.barra.pack_propagate(False)
        self._barra_vacia()
        self.iva_pct_label = f"IVA {porcentaje(cfg.IVA, 0)}"

    def _barra_vacia(self):
        ctk.CTkLabel(self.barra, text="Aquí verás qué parte del precio es costo, ganancia e IVA.",
                     font=fuente(12), text_color=cfg.GRIS_TEXTO).place(relx=0.5, rely=0.5, anchor="center")

    def _cambiar_modo(self, valor):
        modo = MODO_MARGEN if valor == "Margen" else MODO_MARKUP
        self.explicacion.configure(text=EXPLICACION[modo])
        if modo == MODO_MARGEN:
            self.c_porcentaje.parser = p_porcentaje("El margen", maximo=100, permitir_maximo=False)
        else:
            self.c_porcentaje.parser = p_porcentaje("El markup", maximo=1000)
        self.c_porcentaje._validar_en_vivo()

    def calcular(self):
        try:
            nombre, costo, pct = leer_campos(self.c_nombre, self.c_costo, self.c_porcentaje)
            descuento = self.c_descuento.valor()
            modo = MODO_MARGEN if self.modo.get() == "Margen" else MODO_MARKUP
            r = calcular_precio_venta(costo, pct, modo, descuento, cfg.IVA, REDONDEOS[self.redondeo.get()])
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return

        filas = [(texto, pesos(valor)) for texto, valor in r.pasos()[:-1]]
        filas += [("Ganancia por unidad", pesos(r.ganancia)),
                  ("Margen real (sobre el precio)", porcentaje(r.margen_real)),
                  ("Markup real (sobre el costo)", porcentaje(r.markup_real))]
        sub = f"Producto: {nombre}" if nombre else "Producto sin nombre"
        self.resultado.mostrar("Precio final al cliente (IVA incluido)", r.precio_final, pesos, filas,
                               r.advertencias, sub, cfg.ROJO if r.vende_a_perdida else None,
                               filas_destacadas={2})
        self._dibujar_composicion(r)
        self.repo.registrar_historial(
            "Precio", f"{nombre or 'Producto'}: costo {pesos(costo)}, {self.modo.get().lower()} "
                      f"{porcentaje(pct)}, desc. {porcentaje(descuento)}",
            f"Precio final {pesos(r.precio_final)} · ganancia {pesos(r.ganancia)}")

    def _dibujar_composicion(self, r):
        """Barra horizontal que muestra qué parte del precio es costo, ganancia e IVA."""
        for hijo in self.barra.winfo_children():
            hijo.destroy()
        ctk.CTkLabel(self.barra, text="¿De qué está hecho el precio?", font=fuente(13, "bold"),
                     anchor="w").place(x=16, y=8)
        partes = [("Costo", max(r.costo, 0), ("#7C8B84", "#62716A")),
                  ("Ganancia", max(r.ganancia, 0), cfg.VERDE),
                  ("IVA", max(r.iva_valor, 0), cfg.NARANJA)]
        total = sum(p[1] for p in partes) or 1
        x = 0.0
        for nombre, valor, col in partes:
            ancho = valor / total
            if ancho <= 0:
                continue
            bloque = ctk.CTkFrame(self.barra, fg_color=col, corner_radius=6, height=36)
            bloque.place(relx=0.02 + x * 0.96, y=38, relwidth=ancho * 0.96 - 0.004)
            if ancho > 0.1:
                ctk.CTkLabel(bloque, text=f"{nombre} {ancho * 100:.0f} %", text_color="white",
                             font=fuente(11, "bold")).place(relx=0.5, rely=0.5, anchor="center")
            x += ancho

    def limpiar(self):
        for c in (self.c_nombre, self.c_costo, self.c_porcentaje, self.c_descuento):
            c.limpiar()
        self.resultado.limpiar()
        for hijo in self.barra.winfo_children():
            hijo.destroy()
        self._barra_vacia()
        self.c_costo.entrada.focus_set()

    # ------------------------------------------------------------------
    # Pestaña 2: ¿cuánto gano?
    # ------------------------------------------------------------------
    def _crear_pestana_analisis(self, marco):
        marco.grid_columnconfigure(1, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        form = panel(marco)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        titulo_seccion(form, "Analiza un precio que ya tienes",
                       "Útil para revisar los precios de la góndola.").pack(fill="x", padx=16, pady=(16, 10))
        self.a_costo = Campo(form, "Costo unitario ($) *", p_dinero("El costo"), "Ej: 2.500",
                             al_enter=self.analizar)
        self.a_precio = Campo(form, "Precio de venta actual, con IVA ($) *", p_dinero("El precio de venta"),
                              "Ej: 3.500", al_enter=self.analizar)
        for c in (self.a_costo, self.a_precio):
            c.pack(fill="x", padx=16, pady=4)
        boton(form, "Analizar  ⏎", self.analizar, ancho=150).pack(anchor="w", padx=16, pady=16)
        self.analisis = PanelResultado(marco, "Análisis de ganancia")
        self.analisis.grid(row=0, column=1, sticky="nsew")

    def analizar(self):
        try:
            costo, precio = leer_campos(self.a_costo, self.a_precio)
            a = analizar_precio_existente(costo, precio, cfg.IVA)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        if a.ganancia < 0:
            veredicto = (f"Estás perdiendo {pesos(-a.ganancia)} por unidad. Al quitarle el IVA, el precio "
                         f"queda por debajo del costo. Sube el precio.")
        elif a.margen < 0.10:
            veredicto = "Margen bajo (menos del 10 %): la ganancia puede no alcanzar para los gastos del local."
        elif a.margen <= 0.35:
            veredicto = "Margen saludable: está en el rango normal de una tienda de barrio (10 % a 35 %)."
        else:
            veredicto = "Margen alto (más del 35 %): revisa que el precio siga siendo competitivo."
        filas = [("Precio de venta (con IVA)", pesos(a.precio_final)),
                 (f"− IVA incluido ({porcentaje(cfg.IVA, 0)})", pesos(a.iva_valor)),
                 ("= Lo que realmente recibes", pesos(a.base)),
                 ("− Costo", pesos(a.costo)),
                 ("Margen (sobre el precio sin IVA)", porcentaje(a.margen)),
                 ("Markup (sobre el costo)", porcentaje(a.markup))]
        self.analisis.mostrar("Ganancia por unidad", a.ganancia, pesos, filas, [veredicto],
                              color_valor=cfg.ROJO if a.ganancia < 0 else None, filas_destacadas={2})
        self.repo.registrar_historial("Análisis de precio",
                                      f"Costo {pesos(costo)}, precio {pesos(precio)}",
                                      f"Ganancia {pesos(a.ganancia)} · margen {porcentaje(a.margen)}")
