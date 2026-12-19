"""
Dibuja con código un ícono para cada producto de ejemplo del inventario
(assets/productos/<codigo>.png). Son ilustraciones propias, sin derechos de terceros.

Ejecutar:  python herramientas/generar_iconos_productos.py
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "assets" / "productos"
T = 256                     # se dibuja grande y luego se reduce: bordes más suaves
FONDOS = {                  # fondo pastel según la categoría
    "Granos": "#FFF3D6", "Despensa": "#FFE9D6", "Lácteos": "#E3F0FF", "Huevos": "#FFF6E0",
    "Panadería": "#F8E8D4", "Bebidas": "#E0F4F8", "Aseo": "#E6F7EC", "Enlatados": "#ECEFF4",
    "Snacks": "#FFEFD9",
}


def lienzo(categoria):
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8, 8, T - 8, T - 8], radius=52, fill=FONDOS.get(categoria, "#EEF2F0"))
    return img, d


def sombra(d, x0, x1, y):
    d.ellipse([x0, y - 10, x1, y + 10], fill=(0, 0, 0, 40))


def bolsa(d, cuerpo, franja, borde="#00000030"):
    """Bolsa de grano/café: rectángulo con cierre dentado arriba."""
    sombra(d, 70, 186, 222)
    d.rounded_rectangle([68, 58, 188, 218], radius=18, fill=cuerpo, outline=borde, width=3)
    for x in range(68, 188, 12):
        d.polygon([(x, 62), (x + 6, 46), (x + 12, 62)], fill=cuerpo)
    d.rectangle([68, 58, 188, 72], fill=cuerpo)
    d.rounded_rectangle([82, 104, 174, 176], radius=12, fill=franja)


def botella(d, liquido, tapa, etiqueta, ancho=56, alto_liquido=0.75):
    cx = T // 2
    sombra(d, cx - ancho - 6, cx + ancho + 6, 228)
    d.rounded_rectangle([cx - 14, 28, cx + 14, 48], radius=4, fill=tapa)
    d.polygon([(cx - 16, 48), (cx + 16, 48), (cx + ancho, 100), (cx - ancho, 100)], fill="#FFFFFFB0")
    d.rounded_rectangle([cx - ancho, 96, cx + ancho, 226], radius=22, fill="#FFFFFFB0", outline="#00000025",
                        width=3)
    nivel = 226 - int(130 * alto_liquido)
    d.rounded_rectangle([cx - ancho + 6, nivel, cx + ancho - 6, 220], radius=18, fill=liquido)
    d.rectangle([cx - ancho, 136, cx + ancho, 180], fill=etiqueta)
    d.line([(cx - ancho + 14, 104), (cx - ancho + 14, 210)], fill="#FFFFFF90", width=8)


def granos(d, color, cx=128, cy=140, ovalo=(12, 8), n=7, radio=22):
    for i in range(n):
        ang = i * 2 * math.pi / n
        x, y = cx + radio * math.cos(ang), cy + radio * 0.7 * math.sin(ang)
        d.ellipse([x - ovalo[0], y - ovalo[1], x + ovalo[0], y + ovalo[1]], fill=color, outline="#00000030")
    d.ellipse([cx - ovalo[0], cy - ovalo[1], cx + ovalo[0], cy + ovalo[1]], fill=color, outline="#00000030")


# --------------------------------------------------------------------------
# Un dibujo por producto
# --------------------------------------------------------------------------
def arroz(d):
    bolsa(d, "#FFFFFF", "#E53935")
    for i in range(9):
        x, y = 96 + (i % 3) * 32, 116 + (i // 3) * 20
        d.ellipse([x - 9, y - 4, x + 9, y + 4], fill="#FFFDF5", outline="#C9B98F", width=2)


def aceite(d):
    botella(d, "#F9C623", "#2E7D32", "#2E7D32", ancho=50, alto_liquido=0.85)
    for i in range(10):     # girasol en la etiqueta
        ang = i * math.pi / 5
        x, y = 128 + 14 * math.cos(ang), 158 + 14 * math.sin(ang)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill="#FFD54F")
    d.ellipse([118, 148, 138, 168], fill="#6D4C41")


def leche(d):
    sombra(d, 70, 186, 224)
    d.polygon([(76, 70), (180, 70), (192, 214), (64, 214)], fill="#FFFFFF", outline="#90A4AE")
    d.polygon([(76, 70), (180, 70), (168, 44), (88, 44)], fill="#1E88E5")
    d.rounded_rectangle([86, 120, 170, 178], radius=10, fill="#1E88E5")
    d.ellipse([108, 130, 148, 168], fill="#FFFFFF")
    d.ellipse([118, 140, 138, 158], fill="#BBDEFB")


def huevos(d):
    sombra(d, 40, 216, 214)
    d.rounded_rectangle([40, 120, 216, 206], radius=16, fill="#C9A27A", outline="#A07850", width=3)
    for fila, y in enumerate((112, 150)):
        for col in range(4):
            x = 66 + col * 41 + (fila * 10)
            d.ellipse([x - 17, y - 22, x + 17, y + 22], fill="#FFF3E0" if (col + fila) % 2 else "#F5DEB3",
                      outline="#D7B98E", width=2)


def pan(d):
    sombra(d, 46, 210, 210)
    d.rounded_rectangle([46, 112, 210, 200], radius=24, fill="#D9A066")
    d.ellipse([46, 70, 210, 150], fill="#C68642")
    d.rectangle([46, 110, 210, 120], fill="#D9A066")
    for x in (92, 128, 164):
        d.line([(x, 120), (x - 6, 196)], fill="#B07030", width=4)
    d.arc([60, 80, 196, 140], 200, 340, fill="#E8B57A", width=6)


def cafe(d):
    bolsa(d, "#5D4037", "#D7CCC8")
    d.ellipse([104, 118, 152, 162], fill="#4E342E")
    d.arc([112, 116, 144, 164], 260, 100, fill="#D7CCC8", width=5)


def azucar(d):
    bolsa(d, "#FFFFFF", "#1E88E5")
    for x, y in ((104, 126), (132, 126), (118, 148), (146, 148)):
        d.rounded_rectangle([x - 11, y - 11, x + 11, y + 11], radius=3, fill="#FFFFFF", outline="#90CAF9", width=2)


def panela(d):
    sombra(d, 56, 200, 212)
    for desplazamiento, color in ((-26, "#A0522D"), (22, "#B5651D")):
        x = 128 + desplazamiento
        d.polygon([(x - 44, 200), (x + 44, 200), (x + 34, 112), (x - 34, 112)], fill=color, outline="#7A3E12")
        d.polygon([(x - 34, 112), (x + 34, 112), (x + 26, 100), (x - 26, 100)], fill="#C77D3A")


def gaseosa(d):
    botella(d, "#5D1A0B", "#C62828", "#C62828", ancho=46, alto_liquido=0.9)
    d.arc([104, 136, 152, 170], 20, 160, fill="#FFFFFF", width=5)


def agua(d):
    botella(d, "#B3E5FC", "#1565C0", "#29B6F6", ancho=40, alto_liquido=0.8)
    d.polygon([(128, 146), (120, 160), (128, 170), (136, 160)], fill="#FFFFFF")


def papel(d):
    sombra(d, 46, 210, 214)
    for x, y in ((94, 104), (162, 104), (94, 172), (162, 172)):
        d.ellipse([x - 34, y - 34, x + 34, y + 34], fill="#FFFFFF", outline="#B0BEC5", width=3)
        d.ellipse([x - 11, y - 11, x + 11, y + 11], fill="#CFD8DC")


def jabon(d):
    sombra(d, 54, 202, 212)
    d.rounded_rectangle([54, 118, 202, 206], radius=22, fill="#43A047", outline="#2E7D32", width=3)
    d.rounded_rectangle([70, 132, 186, 192], radius=14, fill="#66BB6A")
    for x, y, r in ((92, 92, 16), (128, 74, 22), (166, 96, 13), (146, 108, 9)):
        d.ellipse([x - r, y - r, x + r, y + r], fill="#E1F5FE", outline="#81D4FA", width=3)


def atun(d):
    sombra(d, 50, 206, 210)
    d.ellipse([50, 150, 206, 206], fill="#90A4AE")
    d.rectangle([50, 110, 206, 178], fill="#1565C0")
    d.ellipse([50, 84, 206, 138], fill="#CFD8DC", outline="#90A4AE", width=3)
    d.ellipse([70, 94, 186, 128], outline="#B0BEC5", width=3)
    d.polygon([(100, 150), (140, 136), (162, 150), (140, 164)], fill="#FFFFFF")   # pez
    d.polygon([(162, 150), (178, 138), (178, 162)], fill="#FFFFFF")


def pasta(d):
    sombra(d, 52, 204, 222)
    d.polygon([(70, 214), (186, 214), (176, 70), (80, 70)], fill="#1E88E5", outline="#1565C0")
    d.rectangle([94, 96, 162, 188], fill="#FFFFFF")
    for x in range(100, 160, 8):
        d.line([(x, 40), (x + 2, 184)], fill="#F6C343", width=5)


def frijol(d):
    bolsa(d, "#FFF8E1", "#8D2B1F")
    granos(d, "#B23A2A", ovalo=(13, 9), radio=24)


def galletas(d):
    sombra(d, 44, 212, 210)
    d.rounded_rectangle([44, 140, 212, 204], radius=14, fill="#E53935")
    for i, (x, y) in enumerate(((86, 112), (128, 104), (170, 112))):
        d.rounded_rectangle([x - 30, y - 30, x + 30, y + 30], radius=6, fill="#F2C97D", outline="#C99A4A", width=3)
        for dx in (-14, 0, 14):
            for dy in (-12, 12):
                d.ellipse([x + dx - 3, y + dy - 3, x + dx + 3, y + dy + 3], fill="#C99A4A")


def papas(d):
    sombra(d, 60, 196, 226)
    d.polygon([(70, 52), (186, 52), (196, 218), (60, 218)], fill="#FB8C00", outline="#E65100")
    for y in (52, 218):
        for x in range(60, 196, 14):
            d.polygon([(x, y), (x + 7, y + (-10 if y == 52 else 10)), (x + 14, y)], fill="#FB8C00")
    for x, y, a in ((104, 128, 20), (148, 120, -15), (126, 160, 5)):
        d.ellipse([x - 24, y - 16, x + 24, y + 16], fill="#FFE082", outline="#F9A825", width=3)


def detergente(d):
    sombra(d, 60, 196, 222)
    d.polygon([(64, 80), (192, 80), (192, 218), (64, 218)], fill="#1565C0")
    d.polygon([(64, 80), (192, 80), (176, 56), (80, 56)], fill="#1E88E5")
    d.ellipse([86, 110, 170, 194], fill="#FFFFFF")
    for i in range(8):      # salpicadura naranja
        ang = i * math.pi / 4
        x, y = 128 + 30 * math.cos(ang), 152 + 30 * math.sin(ang)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill="#FF9800")
    d.ellipse([110, 134, 146, 170], fill="#FF9800")


PRODUCTOS = {
    "7701001": ("Granos", arroz), "7701002": ("Despensa", aceite), "7701003": ("Lácteos", leche),
    "7701004": ("Huevos", huevos), "7701005": ("Panadería", pan), "7701006": ("Despensa", cafe),
    "7701007": ("Despensa", azucar), "7701008": ("Despensa", panela), "7701009": ("Bebidas", gaseosa),
    "7701010": ("Bebidas", agua), "7701011": ("Aseo", papel), "7701012": ("Aseo", jabon),
    "7701013": ("Enlatados", atun), "7701014": ("Granos", pasta), "7701015": ("Granos", frijol),
    "7701016": ("Snacks", galletas), "7701017": ("Snacks", papas), "7701018": ("Aseo", detergente),
}


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for codigo, (categoria, dibujar) in PRODUCTOS.items():
        img, d = lienzo(categoria)
        dibujar(d)
        img.resize((128, 128), Image.LANCZOS).save(SALIDA / f"{codigo}.png")
    print(f"{len(PRODUCTOS)} íconos generados en {SALIDA.relative_to(RAIZ)}")

    # Hoja de contacto para revisar todos los íconos de un vistazo
    hoja = Image.new("RGBA", (6 * 136, 3 * 136), "white")
    for i, codigo in enumerate(PRODUCTOS):
        hoja.paste(Image.open(SALIDA / f"{codigo}.png"), ((i % 6) * 136 + 4, (i // 6) * 136 + 4))
    return hoja


if __name__ == "__main__":
    import sys
    hoja = main()
    if len(sys.argv) > 1:
        hoja.save(sys.argv[1])
