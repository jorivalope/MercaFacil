"""Historial de todos los cálculos y operaciones, guardado en la base de datos."""
from tkinter import messagebox

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.reportes import excel
from mercafacil.ui.componentes import Tabla, abrir_archivo, boton, copiar, fuente, toast
from mercafacil.ui.vistas.base import Vista

TIPOS = ["Todos", "Precio", "Análisis de precio", "Venta", "Cotización", "Caja", "Inventario",
         "Punto de equilibrio", "ROI", "CAC", "Fórmula"]


class VistaHistorial(Vista):
    titulo = "Historial"
    ayuda = "Aquí queda todo lo que calculas y vendes. Busca, filtra por tipo, copia o exporta a Excel."

    def __init__(self, master, app):
        super().__init__(master, app)
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", pady=(0, 10))
        self.busqueda = ctk.CTkEntry(barra, placeholder_text="Buscar en el historial…", width=280, height=38,
                                     font=fuente(13))
        self.busqueda.pack(side="left")
        self.busqueda.bind("<KeyRelease>", lambda _e: self.cargar())
        self.tipo = ctk.CTkOptionMenu(barra, values=TIPOS, command=lambda _v: self.cargar(), fg_color=cfg.VERDE,
                                      button_color=cfg.VERDE_HOVER, font=fuente(13))
        self.tipo.pack(side="left", padx=10)
        boton(barra, "Borrar todo", self.borrar, "peligro", 110).pack(side="right")
        boton(barra, "⤓ Excel", self.exportar, "secundario", 90).pack(side="right", padx=6)
        boton(barra, "⧉ Copiar", self.copiar, "secundario", 90).pack(side="right")
        self.tabla = Tabla(self, [("f", "Fecha", 140, "w"), ("t", "Tipo", 140, "w"),
                                  ("d", "Descripción", 380, "w"), ("r", "Resultado", 300, "w")],
                           altura=18, al_doble_clic=self.copiar)
        self.tabla.pack(fill="both", expand=True)

    def al_mostrar(self, **_):
        self.cargar()

    def _filas(self):
        return self.repo.listar_historial(self.busqueda.get(), self.tipo.get())

    def cargar(self):
        self.tabla.cargar([(h["id"], [h["fecha"][:16], h["tipo"], h["descripcion"], h["resultado"]], [])
                           for h in self._filas()], "El historial está vacío")

    def copiar(self):
        valores = self.tabla.valores_seleccionados()
        if not valores:
            toast(self, "Selecciona una fila para copiarla.", "aviso")
            return
        copiar(self, " | ".join(str(v) for v in valores))

    def exportar(self):
        filas = self._filas()
        if not filas:
            toast(self, "No hay nada para exportar.", "aviso")
            return
        ruta = excel.exportar_tabla("Historial", "Historial", ["Fecha", "Tipo", "Descripción", "Resultado"],
                                    [[h["fecha"], h["tipo"], h["descripcion"], h["resultado"]] for h in filas])
        abrir_archivo(self, ruta)

    def borrar(self):
        if messagebox.askyesno("Borrar historial", "¿Borrar TODO el historial de cálculos?\n"
                                                   "Las ventas, la caja y el inventario NO se borran.",
                               icon="warning", parent=self):
            self.repo.borrar_historial()
            self.cargar()
            toast(self, "Historial borrado.", "info")
