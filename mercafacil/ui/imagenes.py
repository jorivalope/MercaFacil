"""
Imágenes de los productos.

Cada producto se muestra con la primera imagen disponible de esta lista:
  1. La foto que eligió el usuario (guardada en %APPDATA%/MercaFacil/imagenes).
  2. El ícono dibujado para los productos de ejemplo (assets/productos/<codigo>.png).
  3. Un ícono automático con las iniciales del producto y un color según su categoría.
"""
import zlib
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageTk, UnidentifiedImageError

from mercafacil import config as cfg
from mercafacil.logica.validacion import ErrorValidacion

TAMANO_GUARDADO = 256
MAXIMO_MB = 15
EXTENSIONES = [("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"), ("Todos los archivos", "*.*")]
COLORES_CATEGORIA = ["#1E8E4E", "#E8790C", "#1F6FB2", "#8E44AD", "#C0392B", "#16A085", "#B7950B", "#5D6D7E"]

_cache: dict = {}   # evita leer el disco en cada fila y mantiene vivas las imágenes de Tk


def _ruta_personalizada(producto) -> Path | None:
    nombre = producto["imagen"] if "imagen" in producto.keys() else ""
    if nombre:
        ruta = cfg.carpeta_imagenes() / nombre
        if ruta.exists():
            return ruta
    return None


def _ruta_por_defecto(producto) -> Path | None:
    ruta = cfg.ruta_recurso(f"assets/productos/{producto['codigo']}.png")
    return ruta if ruta.exists() else None


def tiene_foto_propia(producto) -> bool:
    return _ruta_personalizada(producto) is not None


def _iniciales(nombre: str) -> str:
    palabras = [p for p in nombre.split() if p[:1].isalpha()]
    return "".join(p[0] for p in palabras[:2]).upper() or "?"


def _fuente(tam: int):
    for nombre in ("seguisb.ttf", "arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(nombre, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def icono_iniciales(nombre: str, categoria: str, tam: int = 128) -> Image.Image:
    color = COLORES_CATEGORIA[zlib.crc32(categoria.encode("utf-8")) % len(COLORES_CATEGORIA)]
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([2, 2, tam - 2, tam - 2], radius=tam // 5, fill=color)
    texto = _iniciales(nombre)
    fuente = _fuente(int(tam * 0.42))
    caja = d.textbbox((0, 0), texto, font=fuente)
    d.text(((tam - (caja[2] - caja[0])) / 2 - caja[0], (tam - (caja[3] - caja[1])) / 2 - caja[1]), texto,
           fill="white", font=fuente)
    return img


def imagen_producto(producto, tam: int = 128) -> Image.Image:
    """Devuelve la imagen del producto (PIL) cuadrada del tamaño pedido."""
    ruta = _ruta_personalizada(producto) or _ruta_por_defecto(producto)
    if ruta is not None:
        try:
            with Image.open(ruta) as original:
                return _encuadrar(original, tam)
        except (OSError, UnidentifiedImageError):
            pass   # archivo dañado o borrado: se usa el ícono automático
    return icono_iniciales(producto["nombre"], producto["categoria"], tam)


def icono_tk(producto, tam: int = 30) -> ImageTk.PhotoImage:
    """Imagen lista para una tabla (ttk.Treeview). Se guarda en caché."""
    ruta = _ruta_personalizada(producto) or _ruta_por_defecto(producto)
    marca = ruta.stat().st_mtime if ruta else (producto["nombre"], producto["categoria"])
    clave = (str(ruta), marca, tam)
    if clave not in _cache:
        _cache[clave] = ImageTk.PhotoImage(imagen_producto(producto, tam))
    return _cache[clave]


def _encuadrar(imagen: Image.Image, tam: int) -> Image.Image:
    """Ajusta la imagen dentro de un cuadrado transparente sin deformarla."""
    imagen = imagen.convert("RGBA")
    imagen.thumbnail((tam, tam), Image.LANCZOS)
    lienzo = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    lienzo.paste(imagen, ((tam - imagen.width) // 2, (tam - imagen.height) // 2), imagen)
    return lienzo


def validar_archivo(ruta: str | Path) -> Image.Image:
    """Abre la imagen elegida por el usuario o lanza ErrorValidacion con un mensaje claro."""
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ErrorValidacion("No se encontró el archivo elegido.")
    if ruta.stat().st_size > MAXIMO_MB * 1024 * 1024:
        raise ErrorValidacion(f"La imagen es muy pesada (máximo {MAXIMO_MB} MB).")
    try:
        with Image.open(ruta) as img:
            img.load()
            return _encuadrar(img, TAMANO_GUARDADO)
    except (OSError, UnidentifiedImageError, ValueError):
        raise ErrorValidacion("Ese archivo no es una imagen válida. Usa una foto PNG o JPG.") from None
    except Image.DecompressionBombError:
        raise ErrorValidacion("La imagen es demasiado grande en píxeles.") from None


def guardar_imagen_usuario(origen: str | Path, producto_id: int) -> str:
    """Copia la foto elegida, ya recortada a 256×256, a la carpeta de datos. Devuelve el nombre del archivo."""
    imagen = validar_archivo(origen)
    nombre = f"producto_{producto_id}_{datetime.now():%Y%m%d%H%M%S}.png"
    imagen.save(cfg.carpeta_imagenes() / nombre)
    return nombre
