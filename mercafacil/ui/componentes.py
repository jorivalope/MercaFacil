"""
Componentes visuales reutilizables. Cada pantalla los combina en lugar de
repetir código (por eso el proyecto no es un solo archivo gigante).

  - Campo:          caja de texto con etiqueta que se valida mientras se escribe.
  - Tarjeta:        indicador grande con animación de conteo.
  - Tabla:          tabla con barra de desplazamiento que respeta el modo claro/oscuro.
  - PanelResultado: muestra un resultado con botones Copiar e Imprimir (PDF).
  - toast():        aviso flotante que desaparece solo.
"""
import os
import weakref
from tkinter import ttk

import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.logica import validacion as val
from mercafacil.logica.validacion import ErrorValidacion


# ---------------------------------------------------------------------------
# Fuentes y colores
# ---------------------------------------------------------------------------
def fuente(tam: int = 13, peso: str = "normal") -> ctk.CTkFont:
    return ctk.CTkFont(family=cfg.FUENTE, size=tam, weight=peso)


def modo_oscuro() -> bool:
    return ctk.get_appearance_mode() == "Dark"


def color(pareja) -> str:
    """Escoge el color claro u oscuro de una pareja según el modo actual."""
    if isinstance(pareja, (tuple, list)):
        return pareja[1] if modo_oscuro() else pareja[0]
    return pareja


# ---------------------------------------------------------------------------
# Funciones de validación listas para los campos
# ---------------------------------------------------------------------------
def p_dinero(nombre: str, permitir_cero: bool = False, obligatorio: bool = True):
    return lambda t: val.parsear_numero(t, nombre, minimo=0, permitir_cero=permitir_cero,
                                        obligatorio=obligatorio)


def p_porcentaje(nombre: str, maximo: float = 100, permitir_maximo: bool = True, obligatorio: bool = True):
    return lambda t: val.parsear_porcentaje(t, nombre, maximo=maximo, permitir_maximo=permitir_maximo,
                                            obligatorio=obligatorio)


def p_entero(nombre: str, minimo: int = 1, maximo: int = 1_000_000, obligatorio: bool = True,
             por_defecto: int = 0):
    return lambda t: val.parsear_numero(t, nombre, minimo=minimo, maximo=maximo, entero=True,
                                        obligatorio=obligatorio, por_defecto=por_defecto)


def p_cantidad(nombre: str = "La cantidad", maximo: float = 100_000):
    def parser(t):
        v = val.parsear_numero(t, nombre, minimo=0, maximo=maximo, permitir_cero=False)
        if round(v, 3) != v:
            raise ErrorValidacion(f"{nombre} admite máximo 3 decimales.")
        return v
    return parser


def p_texto(nombre: str, obligatorio: bool = True, largo: int = 80):
    return lambda t: val.validar_texto(t, nombre, obligatorio, largo)


def p_telefono(nombre: str = "El teléfono"):
    def parser(t):
        limpio = "".join((t or "").split())
        if not limpio:
            return ""
        if not limpio.replace("+", "").replace("-", "").isdigit() or not 7 <= len(limpio) <= 15:
            raise ErrorValidacion(f"{nombre} debe tener solo números (entre 7 y 15 dígitos).")
        return limpio
    return parser


def p_documento(nombre: str = "El documento"):
    def parser(t):
        limpio = "".join((t or "").split())
        if not limpio:
            return ""
        if not limpio.replace(".", "").replace("-", "").isdigit() or len(limpio) > 15:
            raise ErrorValidacion(f"{nombre} debe tener solo números, puntos o guion (máx. 15).")
        return limpio
    return parser


# ---------------------------------------------------------------------------
# Campo con validación en vivo
# ---------------------------------------------------------------------------
class Campo(ctk.CTkFrame):
    """Etiqueta + caja de texto + mensaje de ayuda/error debajo."""

    def __init__(self, master, etiqueta: str, parser, placeholder: str = "", ayuda: str = "",
                 ancho: int = 240, al_enter=None, valor_inicial: str = ""):
        super().__init__(master, fg_color="transparent")
        self.parser = parser
        self._ayuda = ayuda
        ctk.CTkLabel(self, text=etiqueta, font=fuente(13, "bold"), anchor="w").pack(fill="x")
        self.entrada = ctk.CTkEntry(self, placeholder_text=placeholder, width=ancho, height=36,
                                    font=fuente(14))
        self.entrada.pack(fill="x", pady=(2, 0))
        self.mensaje = ctk.CTkLabel(self, text=ayuda, font=fuente(11), text_color=cfg.GRIS_TEXTO,
                                    anchor="w", justify="left", wraplength=ancho + 30)
        self.mensaje.pack(fill="x")
        self._borde_normal = self.entrada.cget("border_color")
        self.entrada.bind("<KeyRelease>", self._validar_en_vivo)
        if al_enter:
            self.entrada.bind("<Return>", lambda _e: al_enter())
            self.entrada.bind("<KP_Enter>", lambda _e: al_enter())
        if valor_inicial:
            self.poner(valor_inicial)

    def valor(self):
        """Devuelve el valor ya validado o lanza ErrorValidacion (y marca el campo en rojo)."""
        try:
            resultado = self.parser(self.entrada.get())
        except ErrorValidacion as e:
            self.marcar_error(str(e))
            self.entrada.focus_set()
            raise
        self.limpiar_error()
        return resultado

    def texto(self) -> str:
        return self.entrada.get()

    def poner(self, texto) -> None:
        self.entrada.delete(0, "end")
        self.entrada.insert(0, str(texto))
        self.limpiar_error()

    def limpiar(self) -> None:
        self.entrada.delete(0, "end")
        self.limpiar_error()
        # Devuelve el placeholder cuando el campo queda vacío y sin foco.
        self.entrada._activate_placeholder()  # noqa: SLF001 - método interno de CTk

    def marcar_error(self, mensaje: str) -> None:
        self.entrada.configure(border_color=cfg.ROJO)
        self.mensaje.configure(text="⚠ " + mensaje, text_color=cfg.ROJO)

    def limpiar_error(self) -> None:
        self.entrada.configure(border_color=self._borde_normal)
        self.mensaje.configure(text=self._ayuda, text_color=cfg.GRIS_TEXTO)

    def configurar_estado(self, habilitado: bool) -> None:
        self.entrada.configure(state="normal" if habilitado else "disabled")

    def _validar_en_vivo(self, _evento=None) -> None:
        texto = self.entrada.get()
        if not texto.strip():
            self.limpiar_error()
            return
        try:
            self.parser(texto)
            self.limpiar_error()
        except ErrorValidacion as e:
            self.marcar_error(str(e))
        except Exception:  # noqa: BLE001 - la validación en vivo nunca debe romper nada
            pass


def leer_campos(*campos: Campo) -> list:
    """
    Valida varios campos a la vez. Si alguno falla, marca TODOS los que fallan
    (no solo el primero) y lanza el primer error.
    """
    valores, primer_error = [], None
    for campo in campos:
        try:
            valores.append(campo.valor())
        except ErrorValidacion as e:
            valores.append(None)
            primer_error = primer_error or e
    if primer_error:
        raise primer_error
    return valores


# ---------------------------------------------------------------------------
# Avisos flotantes (toast)
# ---------------------------------------------------------------------------
_COLORES_TOAST = {"ok": cfg.VERDE, "error": cfg.ROJO, "info": cfg.AZUL, "aviso": cfg.NARANJA}
_ICONOS_TOAST = {"ok": "✔", "error": "✖", "info": "ℹ", "aviso": "⚠"}


def toast(widget, mensaje: str, tipo: str = "ok", duracion_ms: int = 3500) -> None:
    raiz = widget.winfo_toplevel()
    anterior = getattr(raiz, "_toast_actual", None)
    if anterior is not None and anterior.winfo_exists():
        anterior.destroy()
    marco = ctk.CTkFrame(raiz, fg_color=_COLORES_TOAST.get(tipo, cfg.VERDE), corner_radius=12)
    ctk.CTkLabel(marco, text=f"{_ICONOS_TOAST.get(tipo, '')}  {mensaje}", text_color="white",
                 font=fuente(13, "bold"), wraplength=380, justify="left").pack(padx=18, pady=12)
    marco.place(relx=1.0, rely=1.0, x=-24, y=-24, anchor="se")
    marco.lift()
    raiz._toast_actual = marco

    def cerrar():
        if marco.winfo_exists():
            marco.destroy()

    raiz.after(duracion_ms, cerrar)


def copiar(widget, texto: str, aviso: str = "Copiado al portapapeles") -> None:
    raiz = widget.winfo_toplevel()
    raiz.clipboard_clear()
    raiz.clipboard_append(texto)
    raiz.update_idletasks()
    toast(widget, aviso, "info", 2200)


def abrir_archivo(widget, ruta) -> None:
    """Abre un PDF o Excel con el programa predeterminado de Windows."""
    try:
        os.startfile(str(ruta))  # noqa: S606 - solo abre archivos que generó el programa
    except OSError:
        toast(widget, f"Archivo guardado en: {ruta}", "info", 6000)


# ---------------------------------------------------------------------------
# Botones con estilo de la marca
# ---------------------------------------------------------------------------
def boton(master, texto: str, comando, tipo: str = "primario", ancho: int = 140, **kw) -> ctk.CTkButton:
    estilos = {
        "primario": dict(fg_color=cfg.VERDE, hover_color=cfg.VERDE_HOVER, text_color="white"),
        "acento": dict(fg_color=cfg.NARANJA, hover_color=cfg.NARANJA_HOVER, text_color="white"),
        "peligro": dict(fg_color=cfg.ROJO, hover_color=cfg.ROJO_HOVER, text_color="white"),
        "secundario": dict(fg_color="transparent", border_width=2, border_color=cfg.VERDE,
                           text_color=cfg.VERDE, hover_color=("#E3F1E9", "#1E3328")),
    }
    opciones = {"height": 38, "corner_radius": 10, "font": fuente(13, "bold"),
                **estilos.get(tipo, estilos["primario"]), **kw}
    return ctk.CTkButton(master, text=texto, command=comando, width=ancho, **opciones)


def panel(master, **kw) -> ctk.CTkFrame:
    """Marco blanco (u oscuro) con borde suave, usado como 'tarjeta' contenedora."""
    opciones = dict(fg_color=cfg.FONDO_PANEL, corner_radius=14, border_width=1, border_color=cfg.BORDE)
    opciones.update(kw)
    return ctk.CTkFrame(master, **opciones)


def pestanas(master, **kw) -> ctk.CTkTabview:
    """Pestañas con los colores de la marca y letra legible."""
    opciones = dict(fg_color="transparent", segmented_button_selected_color=cfg.VERDE,
                    segmented_button_selected_hover_color=cfg.VERDE_HOVER, anchor="w")
    opciones.update(kw)
    vista = ctk.CTkTabview(master, **opciones)
    vista._segmented_button.configure(font=fuente(13, "bold"), height=34)  # noqa: SLF001
    return vista


def titulo_seccion(master, texto: str, subtitulo: str = "") -> ctk.CTkFrame:
    marco = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(marco, text=texto, font=fuente(16, "bold"), anchor="w").pack(fill="x")
    if subtitulo:
        ctk.CTkLabel(marco, text=subtitulo, font=fuente(12), text_color=cfg.GRIS_TEXTO, anchor="w",
                     justify="left", wraplength=520).pack(fill="x")
    return marco


# ---------------------------------------------------------------------------
# Tarjeta de indicador con animación de conteo
# ---------------------------------------------------------------------------
class Tarjeta(ctk.CTkFrame):
    def __init__(self, master, titulo: str, icono: str = "", acento=cfg.VERDE):
        super().__init__(master, fg_color=cfg.FONDO_PANEL, corner_radius=14, border_width=1,
                         border_color=cfg.BORDE)
        ctk.CTkFrame(self, width=6, height=10, fg_color=acento, corner_radius=3).pack(side="left", fill="y",
                                                                           padx=(10, 0), pady=14)
        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(side="left", fill="both", expand=True, padx=14, pady=12)
        ctk.CTkLabel(cuerpo, text=f"{icono}  {titulo}" if icono else titulo, font=fuente(12, "bold"),
                     text_color=cfg.GRIS_TEXTO, anchor="w").pack(fill="x")
        self.valor = ctk.CTkLabel(cuerpo, text="—", font=fuente(24, "bold"), anchor="w")
        self.valor.pack(fill="x")
        self.detalle = ctk.CTkLabel(cuerpo, text="", font=fuente(11), text_color=cfg.GRIS_TEXTO, anchor="w")
        self.detalle.pack(fill="x")
        self._animacion = None

    def poner(self, numero: float, formateador, detalle: str = "", animar: bool = True,
              color_texto=None) -> None:
        """Muestra el valor contando desde 0 (efecto visual) hasta el número final."""
        self.detalle.configure(text=detalle)
        self.valor.configure(text_color=color_texto or ("#1B2420", "#EEF3F0"))
        if self._animacion:
            self.after_cancel(self._animacion)
            self._animacion = None
        if not animar or not numero:
            self.valor.configure(text=formateador(numero))
            return
        pasos = 18

        def paso(i=1):
            if not self.winfo_exists():
                return
            fraccion = 1 - (1 - i / pasos) ** 3      # desaceleración suave (ease-out)
            self.valor.configure(text=formateador(numero * fraccion if i < pasos else numero))
            if i < pasos:
                self._animacion = self.after(28, paso, i + 1)
            else:
                self._animacion = None

        paso()


def animar_etiqueta(etiqueta: ctk.CTkLabel, numero: float, formateador, pasos: int = 16) -> None:
    """Efecto de conteo para cualquier etiqueta (se usa en los resultados principales)."""
    anterior = getattr(etiqueta, "_animacion", None)
    if anterior:
        etiqueta.after_cancel(anterior)

    def paso(i=1):
        if not etiqueta.winfo_exists():
            return
        fraccion = 1 - (1 - i / pasos) ** 3
        etiqueta.configure(text=formateador(numero * fraccion if i < pasos else numero))
        etiqueta._animacion = etiqueta.after(25, paso, i + 1) if i < pasos else None

    paso()


def escribir_animado(etiqueta: ctk.CTkLabel, texto: str, velocidad_ms: int = 22) -> None:
    """Efecto 'máquina de escribir' para el saludo de bienvenida."""
    anterior = getattr(etiqueta, "_animacion", None)
    if anterior:
        etiqueta.after_cancel(anterior)

    def paso(i=1):
        if not etiqueta.winfo_exists():
            return
        etiqueta.configure(text=texto[:i] + ("▌" if i < len(texto) else ""))
        etiqueta._animacion = etiqueta.after(velocidad_ms, paso, i + 1) if i < len(texto) else None

    paso()


# ---------------------------------------------------------------------------
# Tabla (ttk.Treeview) adaptada al modo claro / oscuro
# ---------------------------------------------------------------------------
_tablas = weakref.WeakSet()


def aplicar_estilo_tablas() -> None:
    oscuro = modo_oscuro()
    fondo = "#1E2522" if oscuro else "#FFFFFF"
    texto = "#E6ECE9" if oscuro else "#1B2420"
    encabezado = "#25302B" if oscuro else "#E8F2EC"
    seleccion = "#2DBE6C" if oscuro else "#1E8E4E"
    estilo = ttk.Style()
    try:
        estilo.theme_use("clam")
    except Exception:  # noqa: BLE001
        pass
    # Dos estilos: filas normales y filas más altas para las tablas con imagen de producto.
    for nombre, alto in (("Merca.Treeview", 30), ("MercaImg.Treeview", ALTO_FILA_IMAGEN)):
        estilo.configure(nombre, background=fondo, fieldbackground=fondo, foreground=texto,
                         rowheight=alto, borderwidth=0, font=(cfg.FUENTE, 11))
        estilo.configure(f"{nombre}.Heading", background=encabezado, foreground=texto,
                         font=(cfg.FUENTE, 11, "bold"), relief="flat", padding=6)
        estilo.map(nombre, background=[("selected", seleccion)], foreground=[("selected", "white")])
        estilo.map(f"{nombre}.Heading", background=[("active", encabezado)])
        estilo.layout(nombre, [(f"{nombre}.treearea", {"sticky": "nswe"})])
    for tabla in list(_tablas):
        tabla.actualizar_colores()


ALTO_FILA_IMAGEN = 40
TAM_ICONO_TABLA = 32


class Tabla(ctk.CTkFrame):
    """
    columnas: lista de (id, título, ancho, alineación) donde alineación es "w", "e" o "center".
    con_imagen: agrega una primera columna con la imagen del producto.
    """

    def __init__(self, master, columnas: list[tuple[str, str, int, str]], altura: int = 10,
                 al_doble_clic=None, al_seleccionar=None, con_imagen: bool = False):
        super().__init__(master, fg_color=cfg.FONDO_PANEL, corner_radius=10, border_width=1,
                         border_color=cfg.BORDE)
        ids = [c[0] for c in columnas]
        self.con_imagen = con_imagen
        self.tree = ttk.Treeview(self, columns=ids, show="tree headings" if con_imagen else "headings",
                                 height=altura, style="MercaImg.Treeview" if con_imagen else "Merca.Treeview",
                                 selectmode="browse")
        if con_imagen:
            self.tree.column("#0", width=TAM_ICONO_TABLA + 22, minwidth=TAM_ICONO_TABLA + 22, stretch=False,
                             anchor="center")
            self.tree.heading("#0", text="")
        for ident, titulo, ancho, alineacion in columnas:
            self.tree.heading(ident, text=titulo, anchor=alineacion)
            self.tree.column(ident, width=ancho, minwidth=40, anchor=alineacion,
                             stretch=alineacion == "w")
        barra = ctk.CTkScrollbar(self, command=self.tree.yview)
        self.tree.configure(yscrollcommand=barra.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=(6, 0), pady=6)
        barra.pack(side="right", fill="y", padx=(0, 4), pady=6)
        if al_doble_clic:
            self.tree.bind("<Double-1>", lambda _e: al_doble_clic())
            self.tree.bind("<Return>", lambda _e: al_doble_clic())
        if al_seleccionar:
            self.tree.bind("<<TreeviewSelect>>", lambda _e: al_seleccionar())
        self.vacio = ctk.CTkLabel(self, text="", font=fuente(12), text_color=cfg.GRIS_TEXTO,
                                  fg_color=cfg.FONDO_PANEL)
        _tablas.add(self)
        self.actualizar_colores()

    def actualizar_colores(self) -> None:
        oscuro = modo_oscuro()
        self.tree.tag_configure("par", background="#232C28" if oscuro else "#F5F9F7")
        self.tree.tag_configure("alerta", foreground="#FF7B72" if oscuro else "#C8372D")
        self.tree.tag_configure("bien", foreground="#4ADE80" if oscuro else "#17713E")

    def cargar(self, filas: list, mensaje_vacio: str = "No hay datos para mostrar") -> None:
        """filas: lista de (iid, [valores], [tags]) o (iid, [valores], [tags], imagen) si la tabla tiene imagen."""
        seleccion = self.seleccionado()
        self.tree.delete(*self.tree.get_children())
        for n, fila in enumerate(filas):
            iid, valores, tags = fila[:3]
            etiquetas = list(tags or []) + (["par"] if n % 2 else [])
            opciones = {"image": fila[3]} if self.con_imagen and len(fila) > 3 and fila[3] is not None else {}
            self.tree.insert("", "end", iid=str(iid), values=valores, tags=etiquetas, **opciones)
        if seleccion and self.tree.exists(seleccion):
            self.tree.selection_set(seleccion)
        if filas:
            self.vacio.place_forget()
        else:
            self.vacio.configure(text=mensaje_vacio)
            self.vacio.place(relx=0.5, rely=0.55, anchor="center")

    def seleccionado(self) -> str | None:
        seleccion = self.tree.selection()
        return seleccion[0] if seleccion else None

    def valores_seleccionados(self) -> list | None:
        iid = self.seleccionado()
        return list(self.tree.item(iid, "values")) if iid else None


# ---------------------------------------------------------------------------
# Panel de resultado con Copiar e Imprimir
# ---------------------------------------------------------------------------
class PanelResultado(ctk.CTkFrame):
    """
    Muestra un resultado principal grande, un detalle en filas y notas.
    Ofrece copiar al portapapeles y generar un PDF para imprimir.
    """

    def __init__(self, master, titulo: str = "Resultado", texto_inicial: str = ""):
        super().__init__(master, fg_color=cfg.FONDO_PANEL, corner_radius=14, border_width=1,
                         border_color=cfg.BORDE)
        self._titulo_pdf = titulo
        self._subtitulo_pdf = ""
        self._filas: list[tuple[str, str]] = []
        self._notas: list[str] = []
        self._principal = ("", "")

        ctk.CTkLabel(self, text=titulo, font=fuente(15, "bold"), anchor="w").pack(fill="x", padx=20,
                                                                                  pady=(16, 0))
        self.etq_principal = ctk.CTkLabel(self, text=texto_inicial or "Completa los datos y presiona Calcular",
                                          font=fuente(13), text_color=cfg.GRIS_TEXTO, anchor="w")
        self.etq_principal.pack(fill="x", padx=20)
        self.valor_principal = ctk.CTkLabel(self, text="", font=fuente(34, "bold"), text_color=cfg.VERDE,
                                            anchor="w")
        self.valor_principal.pack(fill="x", padx=20)
        self.cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        self.cuerpo.pack(fill="both", expand=True, padx=20, pady=(6, 0))
        self.etq_notas = ctk.CTkLabel(self, text="", font=fuente(12), text_color=cfg.NARANJA, anchor="w",
                                      justify="left", wraplength=440)
        self.etq_notas.pack(fill="x", padx=20, pady=(4, 0))
        barra = ctk.CTkFrame(self, fg_color="transparent")
        barra.pack(fill="x", padx=20, pady=16)
        self.btn_copiar = boton(barra, "⧉  Copiar", self.copiar, "secundario", 120, state="disabled")
        self.btn_copiar.pack(side="left")
        self.btn_pdf = boton(barra, "⎙  Imprimir / PDF", self.exportar_pdf, "acento", 160, state="disabled")
        self.btn_pdf.pack(side="left", padx=10)

    def mostrar(self, etiqueta: str, valor: float, formateador, filas: list[tuple[str, str]],
                notas: list[str] | None = None, subtitulo_pdf: str = "", color_valor=None,
                filas_destacadas: set[int] | None = None) -> None:
        self._filas, self._notas, self._subtitulo_pdf = filas, notas or [], subtitulo_pdf
        self._principal = (etiqueta, formateador(valor))
        self.etq_principal.configure(text=etiqueta)
        self.valor_principal.configure(text_color=color_valor or cfg.VERDE)
        animar_etiqueta(self.valor_principal, valor, formateador)
        for hijo in self.cuerpo.winfo_children():
            hijo.destroy()
        destacadas = filas_destacadas or set()
        for i, (k, v) in enumerate(filas):
            fila = ctk.CTkFrame(self.cuerpo, fg_color=("#F3F8F5", "#232C28") if i % 2 == 0 else "transparent",
                                corner_radius=6)
            fila.pack(fill="x")
            peso = "bold" if i in destacadas else "normal"
            ctk.CTkLabel(fila, text=k, font=fuente(13, peso), anchor="w").pack(side="left", padx=10, pady=4)
            ctk.CTkLabel(fila, text=v, font=fuente(13, "bold"), anchor="e").pack(side="right", padx=10)
        self.etq_notas.configure(text="\n".join("• " + n for n in self._notas))
        self.btn_copiar.configure(state="normal")
        self.btn_pdf.configure(state="normal")

    def limpiar(self, texto: str = "Completa los datos y presiona Calcular") -> None:
        self.etq_principal.configure(text=texto)
        self.valor_principal.configure(text="")
        for hijo in self.cuerpo.winfo_children():
            hijo.destroy()
        self.etq_notas.configure(text="")
        self.btn_copiar.configure(state="disabled")
        self.btn_pdf.configure(state="disabled")

    def como_texto(self) -> str:
        lineas = [f"{cfg.NOMBRE_NEGOCIO} - {self._titulo_pdf}"]
        if self._subtitulo_pdf:
            lineas.append(self._subtitulo_pdf)
        lineas.append(f"{self._principal[0]}: {self._principal[1]}")
        lineas += [f"  {k}: {v}" for k, v in self._filas]
        lineas += [f"  Nota: {n}" for n in self._notas]
        return "\n".join(lineas)

    def copiar(self) -> None:
        copiar(self, self.como_texto())

    def exportar_pdf(self) -> None:
        from mercafacil.reportes.pdf import pdf_reporte
        filas = [self._principal] + self._filas
        ruta = pdf_reporte(self._titulo_pdf, self._subtitulo_pdf, filas, self._notas)
        toast(self, "PDF generado. Se abrirá para que lo imprimas o lo guardes.", "ok")
        abrir_archivo(self, ruta)
