"""
Ventana principal: menú lateral, encabezado con botón Volver, cambio de tema
y la "red de seguridad" que impide que cualquier error cierre el programa.
"""
import logging
import traceback
from tkinter import messagebox

import customtkinter as ctk
from PIL import Image

from mercafacil import config as cfg
from mercafacil.logica.validacion import ErrorValidacion
from mercafacil.ui.componentes import aplicar_estilo_tablas, fuente, toast
from mercafacil.ui.vistas.acerca import VistaAcerca
from mercafacil.ui.vistas.caja import VistaCaja
from mercafacil.ui.vistas.cotizaciones import VistaCotizaciones
from mercafacil.ui.vistas.formulas import VistaFormulas
from mercafacil.ui.vistas.historial import VistaHistorial
from mercafacil.ui.vistas.indicadores import VistaIndicadores
from mercafacil.ui.vistas.inicio import VistaInicio
from mercafacil.ui.vistas.inventario import VistaInventario
from mercafacil.ui.vistas.precios import VistaPrecios
from mercafacil.ui.vistas.ventas import VistaVentas

# (clave, ícono, texto del menú, clase de la vista)
SECCIONES = [
    ("inicio", "⌂", "Inicio", VistaInicio),
    ("precios", "%", "Calcular precio", VistaPrecios),
    ("ventas", "$", "Vender", VistaVentas),
    ("inventario", "▦", "Inventario", VistaInventario),
    ("caja", "◫", "Caja", VistaCaja),
    ("cotizaciones", "✎", "Cotizaciones", VistaCotizaciones),
    ("indicadores", "◔", "Indicadores", VistaIndicadores),
    ("formulas", "ƒ", "Fórmulas", VistaFormulas),
    ("historial", "◷", "Historial", VistaHistorial),
    ("acerca", "ⓘ", "Acerca de", VistaAcerca),
]

registro = logging.getLogger("mercafacil")


class App(ctk.CTk):
    def __init__(self, repo):
        self.repo = repo
        ctk.set_appearance_mode(repo.leer_ajuste("tema", "Light"))
        ctk.set_default_color_theme("green")
        super().__init__(fg_color=cfg.FONDO)

        self.title(f"{cfg.NOMBRE_NEGOCIO} · Calculadora comercial")
        self.geometry("1320x800")
        self.minsize(1180, 700)
        try:
            self.iconbitmap(str(cfg.ruta_recurso("assets/icono.ico")))
        except Exception:  # noqa: BLE001 - sin ícono el programa funciona igual
            pass
        self.after(0, lambda: self.state("zoomed"))

        # Red de seguridad: cualquier error en un botón o evento llega aquí en vez de cerrar el programa.
        self.report_callback_exception = self._manejar_error

        self.vistas: dict[str, object] = {}
        self.actual: str | None = None
        self.pila: list[str] = []          # historial de navegación para el botón Volver
        self.botones_menu: dict[str, ctk.CTkButton] = {}

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._crear_menu()
        self._crear_area_principal()
        aplicar_estilo_tablas()
        self._atajos()
        self.mostrar("inicio")
        self.actualizar_alertas()
        self.protocol("WM_DELETE_WINDOW", self._cerrar)

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _crear_menu(self):
        menu = ctk.CTkFrame(self, width=236, corner_radius=0, fg_color=cfg.FONDO_LATERAL)
        menu.grid(row=0, column=0, sticky="nsw")
        menu.grid_propagate(False)
        menu.grid_columnconfigure(0, weight=1)

        marca = ctk.CTkFrame(menu, fg_color="transparent")
        marca.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 16))
        try:
            imagen = Image.open(cfg.ruta_recurso("assets/logo.png"))
            ctk.CTkLabel(marca, text="", image=ctk.CTkImage(imagen, imagen, (48, 48))).pack(side="left")
        except OSError:
            pass
        textos = ctk.CTkFrame(marca, fg_color="transparent")
        textos.pack(side="left", padx=10)
        ctk.CTkLabel(textos, text=cfg.NOMBRE_NEGOCIO, font=fuente(21, "bold"), text_color="white",
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(textos, text=cfg.ESLOGAN, font=fuente(11), text_color="#A7D8BC", anchor="w").pack(fill="x")

        for fila, (clave, icono, texto, _clase) in enumerate(SECCIONES, start=1):
            b = ctk.CTkButton(menu, text=f"  {icono}   {texto}", anchor="w", height=40, corner_radius=10,
                              font=fuente(14, "bold"), fg_color="transparent", text_color="#E3F1E9",
                              hover_color=("#16683F", "#1A3326"), command=lambda c=clave: self.mostrar(c))
            b.grid(row=fila, column=0, sticky="ew", padx=12, pady=2)
            self.botones_menu[clave] = b

        menu.grid_rowconfigure(len(SECCIONES) + 1, weight=1)
        abajo = ctk.CTkFrame(menu, fg_color="transparent")
        abajo.grid(row=len(SECCIONES) + 2, column=0, sticky="ew", padx=16, pady=16)
        self.alerta = ctk.CTkButton(abajo, text="", fg_color="#C8372D", hover_color="#A52B23", height=34,
                                    corner_radius=10, font=fuente(12, "bold"),
                                    command=lambda: self.mostrar("inventario", solo_bajo=True))
        self.interruptor = ctk.CTkSwitch(abajo, text="Modo oscuro", command=self.cambiar_tema, font=fuente(13),
                                        text_color="#E3F1E9", progress_color=cfg.NARANJA)
        if ctk.get_appearance_mode() == "Dark":
            self.interruptor.select()
        self.interruptor.pack(fill="x", pady=(8, 4))
        ctk.CTkLabel(abajo, text=f"v{cfg.VERSION} · IVA {cfg.IVA * 100:g} %", font=fuente(11),
                     text_color="#8FBFA4", anchor="w").pack(fill="x")

    def _crear_area_principal(self):
        principal = ctk.CTkFrame(self, fg_color="transparent")
        principal.grid(row=0, column=1, sticky="nsew", padx=24, pady=(16, 18))
        principal.grid_columnconfigure(0, weight=1)
        principal.grid_rowconfigure(1, weight=1)

        cabecera = ctk.CTkFrame(principal, fg_color="transparent")
        cabecera.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cabecera.grid_columnconfigure(1, weight=1)
        self.btn_volver = ctk.CTkButton(cabecera, text="←  Volver", width=100, height=36, corner_radius=10,
                                        font=fuente(13, "bold"), fg_color="transparent", border_width=2,
                                        border_color=cfg.VERDE, text_color=cfg.VERDE,
                                        hover_color=("#E3F1E9", "#1E3328"), command=self.volver)
        self.btn_volver.grid(row=0, column=0, rowspan=2, padx=(0, 16), sticky="w")
        self.etq_titulo = ctk.CTkLabel(cabecera, text="", font=fuente(24, "bold"), anchor="w")
        self.etq_titulo.grid(row=0, column=1, sticky="ew")
        self.etq_ayuda = ctk.CTkLabel(cabecera, text="", font=fuente(13), text_color=cfg.GRIS_TEXTO, anchor="w",
                                      justify="left", wraplength=900)
        self.etq_ayuda.grid(row=1, column=1, sticky="ew")
        ctk.CTkButton(cabecera, text="?  Ayuda", width=90, height=36, corner_radius=10, font=fuente(13, "bold"),
                      fg_color=cfg.NARANJA, hover_color=cfg.NARANJA_HOVER, command=self.ayuda).grid(
            row=0, column=2, rowspan=2, sticky="e")

        self.contenedor = ctk.CTkFrame(principal, fg_color="transparent")
        self.contenedor.grid(row=1, column=0, sticky="nsew")
        self.contenedor.grid_columnconfigure(0, weight=1)
        self.contenedor.grid_rowconfigure(0, weight=1)

    def _atajos(self):
        self.bind("<Alt-Left>", lambda _e: self.volver())
        self.bind("<F1>", lambda _e: self.ayuda())
        self.bind("<Control-d>", lambda _e: self._alternar_tema_teclado())
        self.bind("<Control-D>", lambda _e: self._alternar_tema_teclado())
        for i, (clave, *_resto) in enumerate(SECCIONES[:9], start=1):
            self.bind(f"<Control-Key-{i}>", lambda _e, c=clave: self.mostrar(c))

    # ------------------------------------------------------------------
    # Navegación
    # ------------------------------------------------------------------
    def mostrar(self, clave: str, registrar: bool = True, **parametros):
        if clave not in self.vistas:
            clase = next(s[3] for s in SECCIONES if s[0] == clave)
            self.vistas[clave] = clase(self.contenedor, self)  # se crea la primera vez que se visita
        if self.actual and self.actual != clave:
            self.vistas[self.actual].grid_forget()
            if registrar:
                self.pila.append(self.actual)
                self.pila = self.pila[-30:]
        vista = self.vistas[clave]
        vista.grid(row=0, column=0, sticky="nsew")
        self.actual = clave
        self.etq_titulo.configure(text=vista.titulo)
        self.etq_ayuda.configure(text=vista.ayuda)
        self.btn_volver.configure(state="normal" if self.pila else "disabled")
        for c, b in self.botones_menu.items():
            b.configure(fg_color=cfg.VERDE if c == clave else "transparent")
        vista.al_mostrar(**parametros)

    def volver(self):
        if self.pila:
            self.mostrar(self.pila.pop(), registrar=False)

    def ayuda(self):
        vista = self.vistas.get(self.actual)
        messagebox.showinfo(
            "Ayuda rápida",
            f"{vista.titulo}\n\n{vista.ayuda}\n\n"
            "• Usa el menú de la izquierda para cambiar de sección.\n"
            "• «← Volver» (o Alt + ←) regresa a la pantalla anterior.\n"
            "• Los campos marcados con * son obligatorios. Si un dato está mal, el campo se pone en rojo "
            "y te explica qué corregir.\n"
            "• Los botones «Copiar» e «Imprimir / PDF» aparecen en cada resultado.\n"
            "• Ctrl + D cambia entre modo claro y oscuro.",
            parent=self,
        )

    def actualizar_alertas(self):
        n = len(self.repo.productos_stock_bajo())
        if n:
            self.alerta.configure(text=f"⚠  {n} producto(s) por reponer")
            self.alerta.pack(fill="x", pady=(0, 8), before=self.interruptor)
        else:
            self.alerta.pack_forget()

    # ------------------------------------------------------------------
    # Tema claro / oscuro
    # ------------------------------------------------------------------
    def _alternar_tema_teclado(self):
        if self.interruptor.get():
            self.interruptor.deselect()
        else:
            self.interruptor.select()
        self.cambiar_tema()

    def cambiar_tema(self):
        modo = "Dark" if self.interruptor.get() else "Light"
        ctk.set_appearance_mode(modo)
        self.repo.guardar_ajuste("tema", modo)
        aplicar_estilo_tablas()
        for vista in self.vistas.values():
            vista.al_cambiar_tema()

    # ------------------------------------------------------------------
    # Manejo de errores
    # ------------------------------------------------------------------
    def _manejar_error(self, tipo, valor, rastro):
        """
        Último recurso: si algo falla y nadie lo atrapó, se informa y se registra
        en el archivo errores.log, pero la ventana sigue abierta.
        """
        if isinstance(valor, ErrorValidacion):
            toast(self, str(valor), "error")
            return
        detalle = "".join(traceback.format_exception(tipo, valor, rastro))
        registro.error("Error no controlado:\n%s", detalle)
        if isinstance(valor, PermissionError):
            mensaje = ("No se pudo guardar el archivo. Puede que esté abierto en otro programa (por ejemplo, "
                       "Excel). Ciérralo e inténtalo de nuevo.")
        elif isinstance(valor, OSError):
            mensaje = f"Hubo un problema con un archivo: {valor}"
        else:
            mensaje = "Ocurrió un error inesperado, pero tus datos están a salvo y puedes seguir trabajando."
        messagebox.showerror("Algo salió mal",
                             f"{mensaje}\n\nEl detalle técnico quedó guardado en:\n{cfg.RUTA_LOG}", parent=self)

    def _cerrar(self):
        try:
            self.repo.cx.close()
        finally:
            self.destroy()
