"""
Genera el logo de MercaFácil (assets/logo.png) y el ícono del ejecutable (assets/icono.ico).

Se dibuja con código (Pillow) para no depender de imágenes con derechos de autor.
Ejecutar:  python herramientas/generar_logo.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"

VERDE = (30, 142, 78)
VERDE_OSCURO = (15, 81, 50)
NARANJA = (245, 154, 60)
BLANCO = (255, 255, 255)


def dibujar_logo(tam: int = 1024) -> Image.Image:
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = tam / 100  # trabajamos en una cuadrícula de 100 x 100

    # Fondo: cuadrado redondeado verde con un borde inferior más oscuro (efecto 3D)
    d.rounded_rectangle([2 * s, 4 * s, 98 * s, 98 * s], radius=22 * s, fill=VERDE_OSCURO)
    d.rounded_rectangle([2 * s, 2 * s, 98 * s, 95 * s], radius=22 * s, fill=VERDE)

    grosor = int(6 * s)
    # Manija y canasta del carrito
    d.line([(14 * s, 26 * s), (24 * s, 26 * s), (33 * s, 62 * s), (76 * s, 62 * s)],
           fill=BLANCO, width=grosor, joint="curve")
    d.polygon([(27 * s, 34 * s), (84 * s, 34 * s), (77 * s, 55 * s), (32 * s, 55 * s)], fill=BLANCO)

    # Productos asomando en la canasta (naranja = toque de marca)
    d.rounded_rectangle([38 * s, 22 * s, 50 * s, 38 * s], radius=3 * s, fill=NARANJA)
    d.ellipse([52 * s, 20 * s, 66 * s, 36 * s], fill=NARANJA)

    # Líneas de la canasta (dan la idea de "rejilla" del carrito)
    for x in (45, 58, 70):
        d.line([(x * s, 38 * s), ((x - 1.5) * s, 53 * s)], fill=VERDE, width=int(2.2 * s))

    # Ruedas
    for cx in (39, 71):
        d.ellipse([(cx - 6) * s, 67 * s, (cx + 6) * s, 79 * s], fill=BLANCO)
        d.ellipse([(cx - 2.5) * s, 70.5 * s, (cx + 2.5) * s, 75.5 * s], fill=VERDE)

    # Sonrisa naranja debajo: un negocio amable
    d.arc([30 * s, 70 * s, 80 * s, 92 * s], start=20, end=160, fill=NARANJA, width=int(4 * s))
    return img


def main():
    ASSETS.mkdir(exist_ok=True)
    logo = dibujar_logo(1024)
    logo.resize((512, 512), Image.LANCZOS).save(ASSETS / "logo.png")
    logo.resize((256, 256), Image.LANCZOS).save(
        ASSETS / "icono.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    )
    print("Logo e ícono generados en", ASSETS)


if __name__ == "__main__":
    main()
