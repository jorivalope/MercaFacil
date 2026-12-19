"""
Gráficas con matplotlib integradas en la ventana, con colores que siguen el modo claro/oscuro.
"""
import matplotlib

matplotlib.use("TkAgg")

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from mercafacil.logica.formato import numero  # noqa: E402
from mercafacil.ui.componentes import modo_oscuro  # noqa: E402

VERDE = "#1E8E4E"
VERDE_OSC = "#2DBE6C"
NARANJA = "#F59A3C"
ROJO = "#EF5B50"
AZUL = "#4EA3E8"


def colores() -> dict:
    if modo_oscuro():
        return dict(fondo="#1E2522", texto="#D5DDD9", rejilla="#2E3934", verde=VERDE_OSC)
    return dict(fondo="#FFFFFF", texto="#3A4440", rejilla="#E4EBE7", verde=VERDE)


def formato_miles(valor, _pos=None) -> str:
    """Eje Y abreviado: 1.500.000 -> '1,5 M'."""
    if abs(valor) >= 1_000_000:
        return f"{numero(valor / 1_000_000, 1)} M"
    if abs(valor) >= 1_000:
        return f"{numero(valor / 1_000, 0)} mil"
    return numero(valor, 0)


class Grafica:
    """Envuelve una figura de matplotlib dentro de un widget de Tk."""

    def __init__(self, master, ancho: float = 6, alto: float = 3):
        self.figura = Figure(figsize=(ancho, alto), dpi=100)
        self.ejes = self.figura.add_subplot(111)
        self.lienzo = FigureCanvasTkAgg(self.figura, master=master)
        self.widget = self.lienzo.get_tk_widget()

    def preparar(self, titulo: str = "") -> dict:
        c = colores()
        self.ejes.clear()
        self.figura.set_facecolor(c["fondo"])
        self.ejes.set_facecolor(c["fondo"])
        self.ejes.tick_params(colors=c["texto"], labelsize=8)
        for lado in ("top", "right"):
            self.ejes.spines[lado].set_visible(False)
        for lado in ("left", "bottom"):
            self.ejes.spines[lado].set_color(c["rejilla"])
        self.ejes.grid(axis="y", color=c["rejilla"], linewidth=0.8)
        self.ejes.set_axisbelow(True)
        self.ejes.yaxis.set_major_formatter(FuncFormatter(formato_miles))
        if titulo:
            self.ejes.set_title(titulo, color=c["texto"], fontsize=10, loc="left", fontweight="bold")
        return c

    def mensaje(self, texto: str) -> None:
        c = self.preparar()
        self.ejes.set_xticks([])
        self.ejes.set_yticks([])
        self.ejes.grid(False)
        self.ejes.text(0.5, 0.5, texto, ha="center", va="center", color=c["texto"], fontsize=10,
                       transform=self.ejes.transAxes)
        self.dibujar()

    def dibujar(self) -> None:
        try:
            self.figura.tight_layout()
        except Exception:  # noqa: BLE001 - tight_layout falla si la ventana es diminuta
            pass
        self.lienzo.draw_idle()
