"""
Caja diaria: apertura con una base, ventas del día y cierre (arqueo).

Arqueo de caja = comparar el dinero que DEBERÍA haber (base + ventas en efectivo)
con el dinero que REALMENTE se contó. La diferencia es sobrante o faltante.
"""
from datetime import date

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica.formato import pesos
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.reportes import excel
from mercafacil.ui.componentes import (Campo, Tabla, abrir_archivo, boton, fuente, p_dinero, panel,
                                       titulo_seccion, toast)
from mercafacil.ui.vistas.base import Vista


class VistaCaja(Vista):
    titulo = "Caja del día"
    ayuda = ("Abre la caja en la mañana con el dinero para dar cambio (la base). "
             "En la noche cuenta el efectivo y ciérrala: el programa te dice si sobra o falta dinero.")

    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=2, uniform="c")
        self.grid_columnconfigure(1, weight=3, uniform="c")
        self.grid_rowconfigure(0, weight=1)

        self.izq = panel(self)
        self.izq.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        der = ctk.CTkFrame(self, fg_color="transparent")
        der.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        cab = ctk.CTkFrame(der, fg_color="transparent")
        cab.pack(fill="x")
        ctk.CTkLabel(cab, text="Ventas de hoy", font=fuente(15, "bold")).pack(side="left")
        boton(cab, "⤓ Excel", self.exportar, "secundario", 90).pack(side="right")
        boton(cab, "⎙ Ver recibo", self.ver_recibo, "secundario", 120).pack(side="right", padx=6)
        self.tabla_ventas = Tabla(der, [("n", "N.º", 60, "w"), ("h", "Hora", 70, "center"),
                                        ("m", "Medio de pago", 130, "w"), ("t", "Total", 100, "e")],
                                  altura=9, al_doble_clic=self.ver_recibo)
        self.tabla_ventas.pack(fill="both", expand=True, pady=(6, 12))
        ctk.CTkLabel(der, text="Cierres anteriores", font=fuente(15, "bold"), anchor="w").pack(fill="x")
        self.tabla_cierres = Tabla(der, [("f", "Fecha", 100, "w"), ("b", "Base", 90, "e"),
                                         ("e", "Esperado", 100, "e"), ("c", "Contado", 100, "e"),
                                         ("d", "Diferencia", 100, "e")], altura=5)
        self.tabla_cierres.pack(fill="both", expand=True, pady=(6, 0))

    def al_mostrar(self, **_):
        self._construir_estado()
        hoy = self.repo.ventas_del_dia()
        self.tabla_ventas.cargar([(v["id"], [f"#{v['id']}", v["fecha"][11:16], v["metodo_pago"], pesos(v["total"])],
                                   []) for v in hoy], "Todavía no hay ventas hoy")
        cierres = [c for c in self.repo.historial_cajas() if c["cerrada_en"]]
        self.tabla_cierres.cargar([(c["id"], [c["fecha"], pesos(c["base"]), pesos(c["esperado"]),
                                              pesos(c["contado"]), pesos(c["diferencia"])],
                                    ["alerta"] if c["diferencia"] < 0 else ["bien"] if c["diferencia"] > 0 else [])
                                   for c in cierres], "Aún no hay cierres de caja")

    def _construir_estado(self):
        for hijo in self.izq.winfo_children():
            hijo.destroy()
        caja = self.repo.caja_de_hoy()
        r = self.repo.resumen_dia()
        cont = ctk.CTkFrame(self.izq, fg_color="transparent")
        cont.pack(fill="both", expand=True, padx=18, pady=16)

        if not caja:
            titulo_seccion(cont, "◫  Abrir la caja de hoy",
                           "Escribe con cuánto dinero en efectivo empiezas el día (monedas y billetes para dar "
                           "cambio). Si no tienes base, escribe 0.").pack(fill="x", pady=(0, 12))
            self.c_base = Campo(cont, "Base inicial ($)", p_dinero("La base", permitir_cero=True), "Ej: 100.000",
                                al_enter=self.abrir)
            self.c_base.pack(fill="x")
            boton(cont, "Abrir caja", self.abrir, ancho=160).pack(anchor="w", pady=12)
            if r["n"]:
                ctk.CTkLabel(cont, text=f"Nota: ya hay {r['n']} venta(s) hoy por {pesos(r['total'])}.",
                             font=fuente(12), text_color=cfg.NARANJA, anchor="w").pack(fill="x")
            return

        esperado = self.repo.efectivo_esperado()
        filas = [("Base inicial", pesos(caja["base"])),
                 ("+ Ventas en efectivo", pesos(r["efectivo"])),
                 ("= Efectivo que debe haber", pesos(esperado)),
                 ("Ventas con tarjeta / Nequi / Daviplata", pesos(r["total"] - r["efectivo"])),
                 ("Total vendido hoy", pesos(r["total"])),
                 ("Número de ventas", str(r["n"]))]

        if caja["cerrada_en"]:
            titulo_seccion(cont, "✔  Caja cerrada",
                           f"Se cerró el {caja['cerrada_en'][:16]}.").pack(fill="x", pady=(0, 10))
            filas += [("Dinero contado", pesos(caja["contado"]))]
        else:
            titulo_seccion(cont, "◫  Caja abierta",
                           f"Abierta el {caja['abierta_en'][:16]}").pack(fill="x", pady=(0, 10))

        for i, (k, v) in enumerate(filas):
            fila = ctk.CTkFrame(cont, fg_color=("#F3F8F5", "#232C28") if i % 2 == 0 else "transparent",
                                corner_radius=6)
            fila.pack(fill="x")
            ctk.CTkLabel(fila, text=k, font=fuente(13, "bold" if i == 2 else "normal")).pack(side="left", padx=10,
                                                                                             pady=5)
            ctk.CTkLabel(fila, text=v, font=fuente(13, "bold")).pack(side="right", padx=10)

        if caja["cerrada_en"]:
            self._mostrar_diferencia(cont, caja["diferencia"])
            return

        ctk.CTkLabel(cont, text="Cerrar caja", font=fuente(15, "bold"), anchor="w").pack(fill="x", pady=(18, 4))
        self.c_contado = Campo(cont, "Efectivo contado en caja ($)", p_dinero("El efectivo contado", True),
                               "Ej: 350.000", "Cuenta billetes y monedas al final del día.", al_enter=self.cerrar)
        self.c_contado.pack(fill="x")
        boton(cont, "Cerrar caja", self.cerrar, "acento", 160).pack(anchor="w", pady=12)

    def _mostrar_diferencia(self, master, diferencia: float):
        if abs(diferencia) < 1:
            texto, col = "✔ La caja cuadra perfectamente.", cfg.VERDE
        elif diferencia > 0:
            texto, col = f"Sobran {pesos(diferencia)} en la caja.", cfg.AZUL
        else:
            texto, col = f"Faltan {pesos(-diferencia)} en la caja.", cfg.ROJO
        ctk.CTkLabel(master, text=texto, font=fuente(18, "bold"), text_color=col, anchor="w").pack(fill="x", pady=12)

    def abrir(self):
        try:
            base = self.c_base.valor()
            self.repo.abrir_caja(base)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        self.repo.registrar_historial("Caja", "Apertura de caja", f"Base {pesos(base)}")
        toast(self, f"Caja abierta con {pesos(base)}.", "ok")
        self.al_mostrar()

    def cerrar(self):
        from tkinter import messagebox
        try:
            contado = self.c_contado.valor()
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        esperado = self.repo.efectivo_esperado()
        if not messagebox.askyesno("Cerrar caja", f"Debe haber {pesos(esperado)} y contaste {pesos(contado)}.\n\n"
                                                  "Después de cerrar no se puede modificar. ¿Cerrar la caja?",
                                   parent=self):
            return
        try:
            resultado = self.repo.cerrar_caja(contado)
        except ErrorValidacion as e:
            toast(self, str(e), "error")
            return
        self.repo.registrar_historial("Caja", "Cierre de caja",
                                      f"Esperado {pesos(resultado['esperado'])}, contado {pesos(contado)}, "
                                      f"diferencia {pesos(resultado['diferencia'])}")
        toast(self, "Caja cerrada.", "ok")
        self.al_mostrar()

    def ver_recibo(self):
        iid = self.tabla_ventas.seleccionado()
        if not iid:
            toast(self, "Selecciona una venta de la lista.", "aviso")
            return
        from mercafacil.reportes.pdf import pdf_recibo
        venta, detalle = self.repo.obtener_venta(int(iid))
        abrir_archivo(self, pdf_recibo(venta, detalle))

    def exportar(self):
        ventas = self.repo.ventas_del_dia()
        if not ventas:
            toast(self, "No hay ventas hoy para exportar.", "aviso")
            return
        filas = [[v["id"], v["fecha"], v["metodo_pago"], v["subtotal"], v["descuento"], v["base"], v["iva"],
                  v["total"], v["base"] - v["costo"]] for v in ventas]
        ruta = excel.exportar_tabla(
            f"Ventas_{date.today():%Y%m%d}", "Ventas del día",
            ["N.º", "Fecha", "Medio de pago", "Subtotal", "Descuento", "Base sin IVA", "IVA", "Total",
             "Ganancia"], filas,
            [excel.NUMERO, excel.TEXTO, excel.TEXTO] + [excel.PESOS] * 6,
            totales={3: "suma", 4: "suma", 5: "suma", 6: "suma", 7: "suma", 8: "suma"})
        toast(self, "Ventas exportadas a Excel.", "ok")
        abrir_archivo(self, ruta)
