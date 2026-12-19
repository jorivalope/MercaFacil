"""Pantalla de inicio: resumen del día, accesos rápidos y alertas."""
from datetime import date, datetime, timedelta

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica.formato import numero, pesos
from mercafacil.ui.componentes import Tabla, Tarjeta, boton, escribir_animado, fuente, panel
from mercafacil.ui import imagenes
from mercafacil.ui.componentes import TAM_ICONO_TABLA
from mercafacil.ui.vistas.base import Vista

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre",
         "octubre", "noviembre", "diciembre"]


def fecha_larga(d: date) -> str:
    return f"{DIAS[d.weekday()]} {d.day} de {MESES[d.month - 1]} de {d.year}"


class VistaInicio(Vista):
    titulo = "Inicio"
    ayuda = "Resumen de cómo va el negocio hoy. Usa el menú de la izquierda para ir a cada sección."

    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="t")
        self.grid_rowconfigure(3, weight=1)

        self.saludo = ctk.CTkLabel(self, text="", font=fuente(22, "bold"), anchor="w")
        self.saludo.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 2))
        self.estado_caja = ctk.CTkLabel(self, text="", font=fuente(13), anchor="w", text_color=cfg.GRIS_TEXTO)
        self.estado_caja.grid(row=1, column=0, columnspan=4, sticky="ew", pady=(0, 12))

        self.t_ventas = Tarjeta(self, "Ventas de hoy", "$", cfg.VERDE)
        self.t_utilidad = Tarjeta(self, "Ganancia de hoy", "▲", cfg.AZUL)
        self.t_ticket = Tarjeta(self, "Compra promedio", "◎", cfg.NARANJA)
        self.t_stock = Tarjeta(self, "Productos por reponer", "⚠", cfg.ROJO)
        for i, t in enumerate((self.t_ventas, self.t_utilidad, self.t_ticket, self.t_stock)):
            t.grid(row=2, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 3 else 6))

        # Gráfica de los últimos 7 días
        izq = panel(self)
        izq.grid(row=3, column=0, columnspan=3, sticky="nsew", pady=14, padx=(0, 6))
        self._izq = izq
        self.grafica = None

        # Accesos rápidos + stock bajo
        der = panel(self)
        der.grid(row=3, column=3, sticky="nsew", pady=14, padx=(6, 0))
        ctk.CTkLabel(der, text="Accesos rápidos", font=fuente(15, "bold"), anchor="w").pack(
            fill="x", padx=16, pady=(14, 6))
        for texto, destino, tipo in (("$  Nueva venta", "ventas", "primario"),
                                     ("%  Calcular un precio", "precios", "acento"),
                                     ("✎  Nueva cotización", "cotizaciones", "secundario"),
                                     ("◫  Abrir / cerrar caja", "caja", "secundario")):
            boton(der, texto, lambda d=destino: self.app.mostrar(d), tipo, 200, anchor="w").pack(
                fill="x", padx=16, pady=4)
        ctk.CTkLabel(der, text="Para reponer pronto", font=fuente(15, "bold"), anchor="w").pack(
            fill="x", padx=16, pady=(16, 4))
        self.tabla_stock = Tabla(der, [("p", "Producto", 150, "w"), ("s", "Quedan", 60, "e")], altura=5,
                                 al_doble_clic=lambda: self.app.mostrar("inventario", solo_bajo=True),
                                 con_imagen=True)
        self.tabla_stock.pack(fill="both", expand=True, padx=12, pady=(0, 14))

    def _crear_grafica(self):
        # matplotlib tarda un poco en cargar: se importa solo cuando se necesita.
        from mercafacil.ui.graficas import Grafica
        self.grafica = Grafica(self._izq, 6, 3)
        self.grafica.widget.pack(fill="both", expand=True, padx=12, pady=12)

    def al_mostrar(self, **_):
        ahora = datetime.now()
        saludo = "Buenos días" if ahora.hour < 12 else "Buenas tardes" if ahora.hour < 19 else "Buenas noches"
        escribir_animado(self.saludo, f"¡{saludo}! Así va {cfg.NOMBRE_NEGOCIO} hoy, {fecha_larga(ahora.date())}.")

        caja = self.repo.caja_de_hoy()
        if not caja:
            self.estado_caja.configure(text="◫  La caja de hoy todavía no está abierta. Ábrela en la sección Caja.",
                                       text_color=cfg.NARANJA)
        elif caja["cerrada_en"]:
            self.estado_caja.configure(text="◫  La caja de hoy ya fue cerrada.", text_color=cfg.GRIS_TEXTO)
        else:
            self.estado_caja.configure(text=f"◫  Caja abierta con una base de {pesos(caja['base'])}.",
                                       text_color=cfg.VERDE)

        r = self.repo.resumen_dia()
        self.t_ventas.poner(r["total"], pesos, f"{r['n']} venta(s) registradas")
        self.t_utilidad.poner(r["utilidad"], pesos, "Ventas sin IVA menos costo",
                              color_texto=cfg.ROJO if r["utilidad"] < 0 else None)
        self.t_ticket.poner(r["ticket_promedio"], pesos, "Valor medio por cliente")
        bajos = self.repo.productos_stock_bajo()
        self.t_stock.poner(len(bajos), lambda v: numero(v, 0),
                           "Todo en orden" if not bajos else "Doble clic en la lista para ver",
                           color_texto=cfg.ROJO if bajos else cfg.VERDE)
        self.tabla_stock.cargar([(p["id"], [p["nombre"], numero(p["stock"], 0)], ["alerta"],
                                  imagenes.icono_tk(p, TAM_ICONO_TABLA)) for p in bajos],
                                "¡Todo el inventario está bien!")
        self._dibujar_grafica()

    def _dibujar_grafica(self):
        if self.grafica is None:
            self._crear_grafica()
        hoy = date.today()
        dias = [hoy - timedelta(days=i) for i in range(6, -1, -1)]
        datos = {f["dia"]: f["total"] for f in self.repo.ventas_por_dia(dias[0].isoformat(), hoy.isoformat())}
        valores = [datos.get(d.isoformat(), 0) for d in dias]
        c = self.grafica.preparar("Ventas de los últimos 7 días")
        etiquetas = [DIAS[d.weekday()][:3].capitalize() + f" {d.day}" for d in dias]
        barras = self.grafica.ejes.bar(etiquetas, valores, color=c["verde"], width=0.6)
        barras[-1].set_color("#F59A3C")  # hoy resaltado en naranja
        for barra, valor in zip(barras, valores):
            if valor:
                self.grafica.ejes.annotate(pesos(valor), (barra.get_x() + barra.get_width() / 2, valor),
                                           ha="center", va="bottom", fontsize=7, color=c["texto"],
                                           xytext=(0, 2), textcoords="offset points")
        if not any(valores):
            self.grafica.ejes.set_ylim(0, 1)
            self.grafica.ejes.set_yticks([])
            self.grafica.ejes.text(0.5, 0.5, "Aún no hay ventas esta semana.\nRegistra la primera en «Vender».",
                                   ha="center", va="center", transform=self.grafica.ejes.transAxes,
                                   color=c["texto"], fontsize=10)
        self.grafica.dibujar()

    def al_cambiar_tema(self):
        if self.grafica is not None:
            self._dibujar_grafica()
