"""
Editor del lenguaje FórmulaFácil.

Muestra las fases de un compilador/intérprete para que se vea el proceso:
  1. Tokens (análisis léxico)
  2. Árbol sintáctico (análisis sintáctico, generado por Lark)
  3. Resultados (evaluación)
  + la gramática con la que Lark generó el analizador.
"""
import customtkinter as ctk

from mercafacil import config as cfg
from mercafacil.lenguaje import FUNCIONES, ErrorFormula, ejecutar, obtener_arbol, obtener_tokens
from mercafacil.lenguaje.interprete import arbol_como_texto
from mercafacil.logica.formato import numero
from mercafacil.ui.componentes import Tabla, boton, copiar, fuente, panel, pestanas, toast
from mercafacil.ui.vistas.base import Vista

EJEMPLOS = {
    "Precio con margen e IVA": (
        "# Precio de un paquete de arroz\n"
        "costo = 1900\n"
        "precio = margen(costo, 25%)\n"
        "final = con_iva(precio)\n"
        "subir(final, 50)\n"
    ),
    "Promoción 3x2": (
        "# ¿Cuánto gano si vendo 3 gaseosas al precio de 2?\n"
        "precio = 5500\n"
        "costo = 3600\n"
        "ingreso = sin_iva(precio * 2)\n"
        "ganancia = ingreso - costo * 3\n"
        "margen_real = ganancia / ingreso * 100\n"
    ),
    "Punto de equilibrio": (
        "arriendo = 1800000; servicios = 450000; sueldo = 1300000\n"
        "fijos = arriendo + servicios + sueldo\n"
        "unidades = equilibrio(fijos, 5000, 3600)\n"
        "por_dia = unidades / 30\n"
    ),
    "Venta a crédito (fiado)": (
        "# Cliente lleva un mercado de $600.000 a 3 meses con 2 % mensual\n"
        "mercado = 600000\n"
        "cuota(mercado, 2%, 3)\n"
    ),
    "Ejemplo con error": (
        "# Este ejemplo tiene un error a propósito para ver cómo responde\n"
        "costo = 2500\n"
        "precio = costo * (1 + 30%\n"
    ),
}


class VistaFormulas(Vista):
    titulo = "Fórmulas personalizadas"
    ayuda = ("Escribe tus propias fórmulas en el lenguaje FórmulaFácil y presiona Ejecutar (Ctrl+Enter). "
             "Usa punto para decimales y % para porcentajes. A la derecha están las funciones disponibles.")

    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=2)
        self.grid_rowconfigure(1, weight=3)

        # ----------------------- Editor -----------------------
        editor = panel(self)
        editor.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        barra = ctk.CTkFrame(editor, fg_color="transparent")
        barra.pack(fill="x", padx=14, pady=(12, 6))
        boton(barra, "▶  Ejecutar (Ctrl+Enter)", self.ejecutar, ancho=200).pack(side="left")
        boton(barra, "Limpiar", self.limpiar, "secundario", 90).pack(side="left", padx=8)
        boton(barra, "⧉ Copiar resultados", self.copiar_resultados, "secundario", 160).pack(side="left")
        self.ejemplos = ctk.CTkOptionMenu(barra, values=list(EJEMPLOS), command=self.cargar_ejemplo,
                                          fg_color=cfg.NARANJA, button_color=cfg.NARANJA_HOVER,
                                          button_hover_color=cfg.NARANJA_HOVER, font=fuente(12))
        self.ejemplos.set("Cargar un ejemplo…")
        self.ejemplos.pack(side="right")

        self.texto = ctk.CTkTextbox(editor, font=ctk.CTkFont(family="Consolas", size=15), wrap="none",
                                    border_width=1, border_color=cfg.BORDE, undo=True)
        self.texto.pack(fill="both", expand=True, padx=14)
        self.texto.insert("1.0", EJEMPLOS["Precio con margen e IVA"])
        self.texto.bind("<Control-Return>", lambda _e: (self.ejecutar(), "break")[1])
        self.texto.tag_config("error", background="#F8D7D4", foreground="#8A1C14")
        self.estado = ctk.CTkLabel(editor, text="", font=fuente(12, "bold"), anchor="w", justify="left",
                                   wraplength=700)
        self.estado.pack(fill="x", padx=14, pady=(4, 10))

        # ----------------------- Ayuda de funciones -----------------------
        ayuda = panel(self, width=300)
        ayuda.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=(8, 0))
        ctk.CTkLabel(ayuda, text="Funciones del lenguaje", font=fuente(15, "bold"), anchor="w").pack(
            fill="x", padx=14, pady=(12, 0))
        ctk.CTkLabel(ayuda, text="Doble clic en una para insertarla", font=fuente(11), text_color=cfg.GRIS_TEXTO,
                     anchor="w").pack(fill="x", padx=14)
        lista = ctk.CTkScrollableFrame(ayuda, fg_color="transparent", width=270)
        lista.pack(fill="both", expand=True, padx=6, pady=6)
        for nombre, f in FUNCIONES.items():
            item = ctk.CTkFrame(lista, fg_color=("#F3F8F5", "#232C28"), corner_radius=8)
            item.pack(fill="x", pady=3)
            t = ctk.CTkLabel(item, text=f.ejemplo, font=ctk.CTkFont(family="Consolas", size=12, weight="bold"),
                             text_color=cfg.VERDE, anchor="w", justify="left", wraplength=240)
            t.pack(fill="x", padx=10, pady=(6, 0))
            d = ctk.CTkLabel(item, text=f.ayuda, font=fuente(11), anchor="w", text_color=cfg.GRIS_TEXTO)
            d.pack(fill="x", padx=10, pady=(0, 6))
            for w in (item, t, d):
                w.bind("<Double-Button-1>", lambda _e, n=nombre: self._insertar(f"{n}()"))
        nota = ("Constante: IVA = 0.19\nOperadores: +  -  *  /  ^  ( )\n"
                "Porcentaje: 30% = 0.30\nComentarios: # texto\nSeparar sentencias: Enter o ;")
        ctk.CTkLabel(ayuda, text=nota, font=ctk.CTkFont(family="Consolas", size=11), anchor="w",
                     justify="left").pack(fill="x", padx=14, pady=(0, 12))

        # ----------------------- Fases del compilador -----------------------
        self.fases = pestanas(self, fg_color=cfg.FONDO_PANEL, border_width=1, border_color=cfg.BORDE)
        self.fases.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(10, 0))
        tab_res = self.fases.add("Resultados")
        tab_tok = self.fases.add("1. Tokens (léxico)")
        tab_arb = self.fases.add("2. Árbol (sintáctico)")
        tab_gra = self.fases.add("Gramática (Lark)")

        self.tabla_res = Tabla(tab_res, [("l", "Línea", 60, "center"), ("s", "Sentencia", 320, "w"),
                                         ("v", "Variable", 120, "w"), ("r", "Resultado", 160, "e")], altura=6)
        self.tabla_res.pack(fill="both", expand=True)
        self.tabla_tok = Tabla(tab_tok, [("n", "#", 40, "center"), ("t", "Tipo de token", 120, "w"),
                                         ("d", "Descripción", 200, "w"), ("x", "Texto", 120, "w"),
                                         ("p", "Línea:col", 80, "center")], altura=6)
        self.tabla_tok.pack(fill="both", expand=True)
        self.arbol = ctk.CTkTextbox(tab_arb, font=ctk.CTkFont(family="Consolas", size=13), wrap="none")
        self.arbol.pack(fill="both", expand=True)
        self.gramatica = ctk.CTkTextbox(tab_gra, font=ctk.CTkFont(family="Consolas", size=12), wrap="none")
        self.gramatica.pack(fill="both", expand=True)
        try:
            texto = cfg.ruta_recurso("mercafacil/lenguaje/gramatica.lark").read_text(encoding="utf-8")
        except OSError:
            texto = "No se encontró el archivo de la gramática."
        self.gramatica.insert("1.0", texto)
        self.gramatica.configure(state="disabled")
        self._ultimo = None

    # ------------------------------------------------------------------
    def _insertar(self, texto):
        self.texto.insert("insert", texto)
        self.texto.mark_set("insert", "insert-1c")
        self.texto.focus_set()

    def cargar_ejemplo(self, nombre):
        self.texto.delete("1.0", "end")
        self.texto.insert("1.0", EJEMPLOS[nombre])
        self.ejemplos.set("Cargar un ejemplo…")
        self.ejecutar()

    def limpiar(self):
        self.texto.delete("1.0", "end")
        self.texto.tag_remove("error", "1.0", "end")
        self.estado.configure(text="")
        for t in (self.tabla_res, self.tabla_tok):
            t.cargar([])
        self._poner_arbol("")
        self.texto.focus_set()

    def _poner_arbol(self, texto):
        self.arbol.configure(state="normal")
        self.arbol.delete("1.0", "end")
        self.arbol.insert("1.0", texto)
        self.arbol.configure(state="disabled")

    def ejecutar(self):
        codigo = self.texto.get("1.0", "end-1c")
        self.texto.tag_remove("error", "1.0", "end")

        # Fase 1: tokens. Se muestran aunque después haya errores de sintaxis.
        try:
            tokens = obtener_tokens(codigo)
            self.tabla_tok.cargar([(n, [n + 1, t[0], t[1], t[2], f"{t[3]}:{t[4]}"], [])
                                   for n, t in enumerate(tokens)])
        except ErrorFormula as e:
            self.tabla_tok.cargar([], "Error léxico: " + e.mensaje)

        # Fase 2: árbol sintáctico
        try:
            self._poner_arbol(arbol_como_texto(obtener_arbol(codigo)))
        except ErrorFormula as e:
            self._poner_arbol("No se pudo construir el árbol:\n" + str(e))

        # Fase 3: evaluación
        try:
            resultado = ejecutar(codigo)
        except ErrorFormula as e:
            self._mostrar_error(e)
            return

        filas = [(n, [l.linea, l.texto, l.variable or "—", numero(l.valor, 2)], [])
                 for n, l in enumerate(resultado.lineas)]
        self.tabla_res.cargar(filas, "El programa no tiene sentencias")
        self.fases.set("Resultados")
        self._ultimo = resultado
        ultimo = resultado.ultimo_valor
        self.estado.configure(text=f"✔ Programa ejecutado: {len(resultado.lineas)} sentencia(s). "
                                   f"Último resultado: {numero(ultimo, 2) if ultimo is not None else '—'}",
                              text_color=cfg.VERDE)
        if resultado.lineas:
            primera = codigo.strip().splitlines()[0][:80]
            self.repo.registrar_historial("Fórmula", primera, f"Resultado {numero(ultimo, 2)}")

    def _mostrar_error(self, e: ErrorFormula):
        self.tabla_res.cargar([], "Corrige el error para ver los resultados")
        self._ultimo = None
        ubicacion = f"Línea {e.linea}, columna {e.columna}: " if e.linea else ""
        self.estado.configure(text=f"✖ {ubicacion}{e.mensaje}", text_color=cfg.ROJO)
        if e.linea:
            self.texto.tag_add("error", f"{e.linea}.0", f"{e.linea}.end")
            self.texto.see(f"{e.linea}.0")
        toast(self, "La fórmula tiene un error. Mira el mensaje debajo del editor.", "error")

    def copiar_resultados(self):
        if not self._ultimo or not self._ultimo.lineas:
            toast(self, "Primero ejecuta una fórmula sin errores.", "aviso")
            return
        lineas = [f"{l.texto}  →  {numero(l.valor, 2)}" for l in self._ultimo.lineas]
        copiar(self, "\n".join(lineas))
