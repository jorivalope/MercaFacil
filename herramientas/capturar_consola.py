"""
Toma un pantallazo de la ventana de consola donde se está ejecutando construir.ps1.
Lo usa construir.ps1 cuando la variable MERCAFACIL_CAPTURAS vale 1.

Uso:  python herramientas/capturar_consola.py <nombre>
Resultado: docs/capturas/build/<nombre>.png
"""
import ctypes
import sys
import time
from ctypes import wintypes
from pathlib import Path

from PIL import ImageGrab

SALIDA = Path(__file__).resolve().parent.parent / "docs" / "capturas" / "build"
HWND_TOPMOST, HWND_NOTOPMOST = -1, -2
SWP_NOMOVE, SWP_NOSIZE = 0x0002, 0x0001


def main():
    nombre = sys.argv[1] if len(sys.argv) > 1 else "consola"
    ctypes.windll.shcore.SetProcessDpiAwareness(2)      # coordenadas reales en pantallas escaladas
    user32 = ctypes.windll.user32
    ventana = ctypes.windll.kernel32.GetConsoleWindow()  # la consola que comparte con construir.ps1
    if not ventana:
        print("No hay ventana de consola para capturar.")
        return
    # La ventana se pone encima de las demás un momento para que salga completa en la imagen.
    user32.SetWindowPos(ventana, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
    time.sleep(0.6)
    rect = wintypes.RECT()
    user32.GetWindowRect(ventana, ctypes.byref(rect))
    if rect.right - rect.left <= 0 or rect.bottom - rect.top <= 0:
        # Con Windows Terminal la "ventana de consola" es invisible (0x0): se usa la ventana activa.
        user32.GetWindowRect(user32.GetForegroundWindow(), ctypes.byref(rect))
    if rect.right - rect.left <= 0 or rect.bottom - rect.top <= 0:
        print("No se pudo medir la ventana de consola: no se guarda la captura.")
        user32.SetWindowPos(ventana, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)
        return
    SALIDA.mkdir(parents=True, exist_ok=True)
    ImageGrab.grab((rect.left, rect.top, rect.right, rect.bottom), all_screens=True).save(SALIDA / f"{nombre}.png")
    user32.SetWindowPos(ventana, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)


if __name__ == "__main__":
    main()
