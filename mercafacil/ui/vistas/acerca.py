"""Acerca de: integrantes, tecnologías y atajos de teclado."""
import customtkinter as ctk
from PIL import Image

from mercafacil import config as cfg
from mercafacil.ui.componentes import abrir_archivo, boton, fuente, panel
from mercafacil.ui.vistas.base import Vista

ATAJOS = [
    ("Alt + ←", "Volver a la pantalla anterior"),
    ("Ctrl + 1 … 9", "Ir directo a cada sección del menú"),
    ("Enter", "Calcular / agregar en el formulario activo"),
    ("F12", "Cobrar la venta"),
    ("Ctrl + Enter", "Ejecutar fórmulas"),
    ("Ctrl + D", "Cambiar entre modo claro y oscuro"),
    ("F1", "Ayuda rápida"),
]

TECNOLOGIAS = [
    ("Python 3.12", "Lenguaje de programación"),
    ("CustomTkinter", "Interfaz gráfica moderna con modo claro/oscuro"),
    ("Lark", "Compilador de compiladores: genera el analizador LALR(1) del lenguaje FórmulaFácil"),
    ("SQLite", "Base de datos local (inventario, ventas, caja, historial)"),
    ("openpyxl / reportlab", "Exportación a Excel y PDF"),
    ("matplotlib", "Gráficas"),
    ("PyInstaller + Inno Setup", "Compilación a .exe e instalador para Windows"),
]


class VistaAcerca(Vista):
    titulo = "Acerca de MercaFácil"
    ayuda = "Información del proyecto, del equipo y atajos de teclado."

    def __init__(self, master, app):
        super().__init__(master, app)
        cont = ctk.CTkScrollableFrame(self, fg_color="transparent")
        cont.pack(fill="both", expand=True)
        cont.grid_columnconfigure((0, 1), weight=1, uniform="a")

        cab = panel(cont)
        cab.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        try:
            imagen = Image.open(cfg.ruta_recurso("assets/logo.png"))
            ctk.CTkLabel(cab, text="", image=ctk.CTkImage(imagen, imagen, (96, 96))).pack(side="left", padx=20, pady=16)
        except OSError:
            pass
        info = ctk.CTkFrame(cab, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, pady=16)
        ctk.CTkLabel(info, text=cfg.NOMBRE_NEGOCIO, font=fuente(30, "bold"), text_color=cfg.VERDE,
                     anchor="w").pack(fill="x")
        ctk.CTkLabel(info, text=f"Calculadora comercial para minimercados · versión {cfg.VERSION}",
                     font=fuente(14), anchor="w").pack(fill="x")
        ctk.CTkLabel(info, text=f"{cfg.ASIGNATURA} · {cfg.INSTITUCION}", font=fuente(12),
                     text_color=cfg.GRIS_TEXTO, anchor="w").pack(fill="x")

        equipo = panel(cont)
        equipo.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        ctk.CTkLabel(equipo, text="Equipo de desarrollo", font=fuente(16, "bold"), anchor="w").pack(
            fill="x", padx=18, pady=(16, 6))
        for nombre in cfg.INTEGRANTES:
            ctk.CTkLabel(equipo, text="•  " + nombre, font=fuente(14), anchor="w").pack(fill="x", padx=18)
        ctk.CTkLabel(equipo, text=f"Docente: {cfg.DOCENTE}", font=fuente(13), text_color=cfg.GRIS_TEXTO,
                     anchor="w").pack(fill="x", padx=18, pady=(10, 0))
        ctk.CTkLabel(equipo, text="Atajos de teclado", font=fuente(16, "bold"), anchor="w").pack(
            fill="x", padx=18, pady=(18, 6))
        for tecla, accion in ATAJOS:
            fila = ctk.CTkFrame(equipo, fg_color="transparent")
            fila.pack(fill="x", padx=18, pady=1)
            ctk.CTkLabel(fila, text=tecla, font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), width=120,
                         anchor="w", text_color=cfg.NARANJA).pack(side="left")
            ctk.CTkLabel(fila, text=accion, font=fuente(12), anchor="w").pack(side="left")
        botones = ctk.CTkFrame(equipo, fg_color="transparent")
        botones.pack(fill="x", padx=18, pady=16)
        boton(botones, "Abrir carpeta de archivos", lambda: abrir_archivo(self, cfg.carpeta_exportes()),
              "secundario", 200).pack(side="left")
        manual = cfg.ruta_recurso("docs/Manual_de_usuario.pdf")
        if manual.exists():
            boton(botones, "Manual de usuario", lambda: abrir_archivo(self, manual), "acento", 160).pack(
                side="left", padx=8)

        tec = panel(cont)
        tec.grid(row=1, column=1, sticky="nsew", padx=(6, 0))
        ctk.CTkLabel(tec, text="Tecnologías", font=fuente(16, "bold"), anchor="w").pack(fill="x", padx=18,
                                                                                        pady=(16, 6))
        for nombre, desc in TECNOLOGIAS:
            ctk.CTkLabel(tec, text=nombre, font=fuente(13, "bold"), text_color=cfg.VERDE, anchor="w").pack(
                fill="x", padx=18, pady=(6, 0))
            ctk.CTkLabel(tec, text=desc, font=fuente(12), anchor="w", justify="left", wraplength=360).pack(
                fill="x", padx=18)
        ctk.CTkLabel(tec, text=f"Los datos se guardan en:\n{cfg.RUTA_BD}", font=fuente(11),
                     text_color=cfg.GRIS_TEXTO, anchor="w", justify="left", wraplength=380).pack(
            fill="x", padx=18, pady=16)
