"""
Indicadores del negocio: punto de equilibrio, ROI, CAC y utilidad del mes.
"""
import calendar
from datetime import date

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica import indicadores as ind
from mercafacil.logica.formato import numero, pesos, porcentaje
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.reportes import excel
from mercafacil.ui.componentes import (pestanas, Campo, PanelResultado, Tabla, abrir_archivo, boton, fuente, leer_campos,
                                       p_dinero, p_entero, panel, titulo_seccion, toast)
from mercafacil.ui.vistas.base import Vista
from mercafacil.ui.vistas.inicio import MESES


class VistaIndicadores(Vista):
    titulo = "Indicadores del negocio"
    ayuda = "Elige una pestaña, llena los datos y presiona Calcular. Cada campo explica qué debes escribir."

    def __init__(self, master, app):
        super().__init__(master, app)
        self.graficas = {}
        self._ultimo_pe = None
        self.pestanas = pestanas(self, command=self._al_cambiar_pestana)
        self.pestanas.pack(fill="both", expand=True)
        self._crear_equilibrio(self.pestanas.add("Punto de equilibrio"))
        self._crear_roi(self.pestanas.add("Retorno de inversión (ROI)"))
        self._crear_cac(self.pestanas.add("Costo por cliente (CAC)"))
        self._crear_utilidad(self.pestanas.add("Utilidad del mes"))

    def _grafica(self, clave, master):
        if clave not in self.graficas:
            from mercafacil.ui.graficas import Grafica
            g = Grafica(master, 5, 2.6)
            g.widget.pack(fill="both", expand=True, padx=10, pady=10)
            self.graficas[clave] = g
        return self.graficas[clave]

    def _formulario(self, marco, titulo, subtitulo):
        marco.grid_columnconfigure(1, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        form = panel(marco)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        cont = ctk.CTkScrollableFrame(form, fg_color="transparent", width=300)
        cont.pack(fill="both", expand=True, padx=6, pady=6)
        titulo_seccion(cont, titulo, subtitulo).pack(fill="x", padx=8, pady=(6, 10))
        der = ctk.CTkFrame(marco, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew")
        return cont, der

    # ------------------------------------------------------------------
    # Punto de equilibrio
    # ------------------------------------------------------------------
    def _crear_equilibrio(self, marco):
        cont, der = self._formulario(marco, "¿Cuánto debo vender para no perder?",
                                     "El punto de equilibrio es la venta mínima del mes para cubrir todos los "
                                     "gastos fijos. Por encima de ese punto empieza la ganancia.")
        self.pe_fijos = Campo(cont, "Gastos fijos del mes ($) *", p_dinero("Los gastos fijos"), "Ej: 3.500.000",
                              "Arriendo + servicios + sueldos + otros.", al_enter=self.calcular_equilibrio)
        self.pe_precio = Campo(cont, "Precio promedio de venta por unidad ($) *", p_dinero("El precio"),
                               "Ej: 5.000", "Sin IVA: el IVA es del Estado, no de la tienda.",
                               al_enter=self.calcular_equilibrio)
        self.pe_costo = Campo(cont, "Costo promedio por unidad ($) *", p_dinero("El costo", permitir_cero=True),
                              "Ej: 3.600", "Lo que te cuesta cada unidad vendida.", al_enter=self.calcular_equilibrio)
        for c in (self.pe_fijos, self.pe_precio, self.pe_costo):
            c.pack(fill="x", padx=8, pady=3)
        boton(cont, "Calcular  ⏎", self.calcular_equilibrio, ancho=150).pack(anchor="w", padx=8, pady=12)
        self.pe_resultado = PanelResultado(der, "Punto de equilibrio")
        self.pe_resultado.pack(fill="x")
        self.pe_marco_grafica = panel(der)
        self.pe_marco_grafica.pack(fill="both", expand=True, pady=(12, 0))

    def calcular_equilibrio(self):
        try:
            fijos, precio, costo = leer_campos(self.pe_fijos, self.pe_precio, self.pe_costo)
            r = ind.punto_equilibrio(fijos, precio, costo)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        filas = [("Unidades a vender en el mes", numero(r.unidades)),
                 ("Unidades por día (30 días)", numero(r.unidades_diarias, 1)),
                 ("Cada unidad deja para gastos fijos", pesos(r.margen_contribucion)),
                 ("Razón de contribución", porcentaje(r.razon_contribucion))]
        notas = [f"Debes vender {pesos(r.ventas_pesos)} al mes (sin IVA), unas {numero(r.unidades_diarias, 0)} "
                 f"unidades diarias, solo para cubrir los gastos. Desde ahí empieza la ganancia."]
        self.pe_resultado.mostrar("Ventas mínimas al mes (sin IVA)", r.ventas_pesos, pesos, filas, notas,
                                  f"Gastos fijos {pesos(fijos)} · precio {pesos(precio)} · costo {pesos(costo)}")
        self._ultimo_pe = r
        self._grafica_equilibrio(r)
        self.repo.registrar_historial("Punto de equilibrio", f"Fijos {pesos(fijos)}, precio {pesos(precio)}, "
                                                             f"costo {pesos(costo)}",
                                      f"{numero(r.unidades)} unidades · {pesos(r.ventas_pesos)}")

    def _grafica_equilibrio(self, r):
        g = self._grafica("pe", self.pe_marco_grafica)
        c = g.preparar("Ingresos vs. costos totales")
        maximo = max(r.unidades * 2, 10)
        x = [0, maximo]
        g.ejes.plot(x, [0, maximo * r.precio_unitario], color=c["verde"], linewidth=2.2, label="Ingresos")
        g.ejes.plot(x, [r.costos_fijos, r.costos_fijos + maximo * r.costo_variable], color="#EF5B50",
                    linewidth=2.2, label="Costos totales")
        g.ejes.axhline(r.costos_fijos, color="#9AA6A0", linestyle=":", linewidth=1, label="Gastos fijos")
        g.ejes.scatter([r.unidades], [r.ventas_pesos], color="#F59A3C", zorder=5, s=60)
        g.ejes.annotate(f"Equilibrio\n{numero(r.unidades)} und.", (r.unidades, r.ventas_pesos), xytext=(10, -28),
                        textcoords="offset points", color=c["texto"], fontsize=8)
        g.ejes.fill_between([r.unidades, maximo], [r.ventas_pesos, maximo * r.precio_unitario],
                            [r.ventas_pesos, r.costos_fijos + maximo * r.costo_variable], color=c["verde"], alpha=0.12)
        g.ejes.set_xlabel("Unidades vendidas en el mes", color=c["texto"], fontsize=8)
        g.ejes.legend(fontsize=8, frameon=False, labelcolor=c["texto"])
        g.dibujar()

    # ------------------------------------------------------------------
    # ROI
    # ------------------------------------------------------------------
    def _crear_roi(self, marco):
        cont, der = self._formulario(marco, "¿Valió la pena la inversión?",
                                     "Ejemplo: compraste una nevera de bebidas por $3.000.000 y en un año la "
                                     "ganancia de las bebidas fue $4.200.000.")
        self.roi_inv = Campo(cont, "Inversión ($) *", p_dinero("La inversión"), "Ej: 3.000.000",
                             al_enter=self.calcular_roi)
        self.roi_ing = Campo(cont, "Ganancia o ingresos que generó ($) *", p_dinero("Lo que generó", True),
                             "Ej: 4.200.000", al_enter=self.calcular_roi)
        for c in (self.roi_inv, self.roi_ing):
            c.pack(fill="x", padx=8, pady=3)
        boton(cont, "Calcular  ⏎", self.calcular_roi, ancho=150).pack(anchor="w", padx=8, pady=12)
        self.roi_resultado = PanelResultado(der, "Retorno de la inversión (ROI)")
        self.roi_resultado.pack(fill="both", expand=True)

    def calcular_roi(self):
        try:
            inversion, ingresos = leer_campos(self.roi_inv, self.roi_ing)
            r = ind.roi(inversion, ingresos)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        filas = [("Inversión", pesos(r.inversion)), ("Lo que generó", pesos(r.ingresos)),
                 ("Ganancia neta", pesos(r.ganancia)),
                 ("Pesos que vuelven por cada $1", f"$ {numero(r.por_cada_peso, 2)}")]
        self.roi_resultado.mostrar("ROI", r.roi, lambda v: porcentaje(v, 1), filas, [r.interpretacion],
                                   f"Inversión {pesos(inversion)} · generó {pesos(ingresos)}",
                                   cfg.ROJO if r.roi < 0 else None)
        self.repo.registrar_historial("ROI", f"Inversión {pesos(inversion)}, generó {pesos(ingresos)}",
                                      f"ROI {porcentaje(r.roi)}")

    # ------------------------------------------------------------------
    # CAC
    # ------------------------------------------------------------------
    def _crear_cac(self, marco):
        cont, der = self._formulario(marco, "¿Cuánto me cuesta conseguir un cliente?",
                                     "Ejemplo: repartiste volantes y pagaste publicidad en redes; llegaron "
                                     "clientes nuevos que antes no compraban en la tienda.")
        self.cac_gasto = Campo(cont, "Gasto en publicidad ($) *", p_dinero("El gasto en publicidad"),
                               "Ej: 300.000", "Volantes, redes sociales, perifoneo…", al_enter=self.calcular_cac)
        self.cac_clientes = Campo(cont, "Clientes nuevos que llegaron *",
                                  p_entero("El número de clientes", minimo=0), "Ej: 40", al_enter=self.calcular_cac)
        self.cac_ganancia = Campo(cont, "Ganancia promedio por compra ($)",
                                  p_dinero("La ganancia por compra", True, obligatorio=False), "Ej: 3.000",
                                  "Opcional: para saber en cuántas compras recuperas lo invertido.",
                                  al_enter=self.calcular_cac)
        for c in (self.cac_gasto, self.cac_clientes, self.cac_ganancia):
            c.pack(fill="x", padx=8, pady=3)
        boton(cont, "Calcular  ⏎", self.calcular_cac, ancho=150).pack(anchor="w", padx=8, pady=12)
        self.cac_resultado = PanelResultado(der, "Costo de adquisición de clientes (CAC)")
        self.cac_resultado.pack(fill="both", expand=True)

    def calcular_cac(self):
        try:
            gasto, clientes, ganancia = leer_campos(self.cac_gasto, self.cac_clientes, self.cac_ganancia)
            if clientes == 0:
                self.cac_clientes.marcar_error("Con 0 clientes no se puede dividir: escribe al menos 1.")
            r = ind.cac(gasto, int(clientes), ganancia)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        filas = [("Gasto en publicidad", pesos(r.gasto_marketing)), ("Clientes nuevos", numero(r.clientes_nuevos))]
        notas = []
        if r.compras_para_recuperar is not None:
            filas.append(("Compras para recuperar la inversión", numero(r.compras_para_recuperar, 1)))
            notas.append(f"Cada cliente nuevo debe comprar unas {numero(r.compras_para_recuperar, 0)} veces "
                         f"para pagar lo que costó atraerlo.")
        else:
            notas.append("Escribe la ganancia por compra para saber cuándo recuperas lo invertido.")
        self.cac_resultado.mostrar("Costo por cada cliente nuevo", r.cac, pesos, filas, notas,
                                   f"Publicidad {pesos(gasto)} · {numero(clientes)} clientes")
        self.repo.registrar_historial("CAC", f"Publicidad {pesos(gasto)}, {numero(clientes)} clientes nuevos",
                                      f"CAC {pesos(r.cac)}")

    # ------------------------------------------------------------------
    # Utilidad del mes (con datos reales de las ventas)
    # ------------------------------------------------------------------
    def _crear_utilidad(self, marco):
        marco.grid_columnconfigure(1, weight=1)
        marco.grid_rowconfigure(0, weight=1)
        form = panel(marco)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        titulo_seccion(form, "¿Cuánto ganó la tienda este mes?",
                       "Toma las ventas reales registradas y les resta el costo de la mercancía y los "
                       "gastos fijos.").pack(fill="x", padx=16, pady=(16, 10))
        hoy = date.today()
        self.meses = []
        for i in range(12):
            m, a = hoy.month - i, hoy.year
            while m <= 0:
                m += 12
                a -= 1
            self.meses.append((f"{MESES[m - 1].capitalize()} {a}", a, m))
        ctk.CTkLabel(form, text="Mes", font=fuente(13, "bold"), anchor="w").pack(fill="x", padx=16)
        self.mes = ctk.CTkOptionMenu(form, values=[m[0] for m in self.meses], fg_color=cfg.VERDE,
                                     button_color=cfg.VERDE_HOVER, command=lambda _v: self.calcular_utilidad())
        self.mes.pack(fill="x", padx=16, pady=(2, 10))
        self.ut_gastos = Campo(form, "Gastos fijos del mes ($)", p_dinero("Los gastos", True, obligatorio=False),
                               "Ej: 3.500.000", "Arriendo, servicios, sueldos. Se recuerda para la próxima vez.",
                               al_enter=self.calcular_utilidad,
                               valor_inicial=self.repo.leer_ajuste("gastos_fijos", ""))
        self.ut_gastos.pack(fill="x", padx=16)
        botones = ctk.CTkFrame(form, fg_color="transparent")
        botones.pack(fill="x", padx=16, pady=12)
        boton(botones, "Calcular  ⏎", self.calcular_utilidad, ancho=130).pack(side="left")
        boton(botones, "⤓ Excel", self.exportar_mes, "secundario", 90).pack(side="left", padx=8)

        ctk.CTkLabel(form, text="Productos más vendidos", font=fuente(14, "bold"), anchor="w").pack(
            fill="x", padx=16, pady=(8, 4))
        self.tabla_top = Tabla(form, [("p", "Producto", 150, "w"), ("u", "Und.", 50, "e"), ("v", "Vendido", 90, "e")],
                               altura=5)
        self.tabla_top.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        der = ctk.CTkFrame(marco, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew")
        self.ut_resultado = PanelResultado(der, "Utilidad del mes")
        self.ut_resultado.pack(fill="x")
        self.ut_marco_grafica = panel(der)
        self.ut_marco_grafica.pack(fill="both", expand=True, pady=(12, 0))

    def _rango_mes(self):
        _, anio, mes = next(m for m in self.meses if m[0] == self.mes.get())
        ultimo = calendar.monthrange(anio, mes)[1]
        return date(anio, mes, 1).isoformat(), date(anio, mes, ultimo).isoformat(), anio, mes, ultimo

    def calcular_utilidad(self):
        try:
            gastos = self.ut_gastos.valor()
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        self.repo.guardar_ajuste("gastos_fijos", self.ut_gastos.texto().strip())
        desde, hasta, anio, mes, ultimo = self._rango_mes()
        r = self.repo.resumen_periodo(desde, hasta)
        u = ind.utilidad(r["base"], r["costo"], gastos)
        filas = [("Ventas totales (con IVA)", pesos(r["total"])), ("− IVA a pagar a la DIAN", pesos(r["iva"])),
                 ("= Ventas sin IVA", pesos(u.ingresos)), ("− Costo de la mercancía vendida", pesos(u.costo_ventas)),
                 ("= Utilidad bruta", pesos(u.utilidad_bruta)), ("− Gastos fijos", pesos(u.gastos)),
                 ("Margen neto", porcentaje(u.margen_neto)), ("Número de ventas", numero(r["n"]))]
        notas = []
        if r["n"] == 0:
            notas.append("No hay ventas registradas en este mes. Registra ventas en «Vender».")
        elif u.utilidad_neta < 0:
            notas.append("Este mes hubo pérdida: las ventas no alcanzaron a cubrir costos y gastos fijos.")
        self.ut_resultado.mostrar("Utilidad neta", u.utilidad_neta, pesos, filas, notas, self.mes.get(),
                                  cfg.ROJO if u.utilidad_neta < 0 else None, filas_destacadas={2, 4})
        self.tabla_top.cargar([(n, [t["nombre"], numero(t["unidades"]), pesos(t["vendido"])], [])
                               for n, t in enumerate(self.repo.top_productos(desde, hasta))], "Sin ventas")
        self._grafica_mes(desde, hasta, anio, mes, ultimo)

    def _grafica_mes(self, desde, hasta, anio, mes, ultimo):
        g = self._grafica("ut", self.ut_marco_grafica)
        c = g.preparar(f"Ventas por día · {MESES[mes - 1]} {anio}")
        datos = {f["dia"]: (f["total"], f["utilidad"]) for f in self.repo.ventas_por_dia(desde, hasta)}
        dias = list(range(1, ultimo + 1))
        ventas = [datos.get(date(anio, mes, d).isoformat(), (0, 0))[0] for d in dias]
        ganancia = [datos.get(date(anio, mes, d).isoformat(), (0, 0))[1] for d in dias]
        g.ejes.bar(dias, ventas, color=c["verde"], label="Ventas")
        g.ejes.plot(dias, ganancia, color="#F59A3C", marker="o", markersize=3, linewidth=1.5, label="Ganancia")
        g.ejes.set_xlim(0.3, ultimo + 0.7)
        if not any(ventas):
            g.ejes.set_ylim(0, 1)
            g.ejes.set_yticks([])
            g.ejes.text(0.5, 0.5, "No hay ventas registradas en este mes.", ha="center", va="center",
                        transform=g.ejes.transAxes, color=c["texto"], fontsize=10)
        g.ejes.legend(fontsize=8, frameon=False, labelcolor=c["texto"])
        g.dibujar()

    def exportar_mes(self):
        desde, hasta, *_ = self._rango_mes()
        ventas = self.repo.listar_ventas(desde, hasta)
        if not ventas:
            toast(self, "No hay ventas en ese mes para exportar.", "aviso")
            return
        ruta = excel.exportar_tabla(
            f"Ventas_{desde[:7]}", f"Ventas {self.mes.get()}",
            ["N.º", "Fecha", "Medio de pago", "Base sin IVA", "IVA", "Total", "Costo", "Ganancia"],
            [[v["id"], v["fecha"], v["metodo_pago"], v["base"], v["iva"], v["total"], v["costo"], v["base"] - v["costo"]]
             for v in ventas],
            [excel.NUMERO, excel.TEXTO, excel.TEXTO] + [excel.PESOS] * 5,
            totales={3: "suma", 4: "suma", 5: "suma", 6: "suma", 7: "suma"})
        abrir_archivo(self, ruta)

    # ------------------------------------------------------------------
    def al_mostrar(self, **_):
        if self.pestanas.get() == "Utilidad del mes":
            self.calcular_utilidad()

    def _al_cambiar_pestana(self):
        if self.pestanas.get() == "Utilidad del mes":
            self.calcular_utilidad()

    def al_cambiar_tema(self):
        # Vuelve a dibujar las gráficas que ya existen con los colores del nuevo modo.
        if "ut" in self.graficas:
            self.calcular_utilidad()
        if self._ultimo_pe is not None:
            self._grafica_equilibrio(self._ultimo_pe)
