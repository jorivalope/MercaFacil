# -*- mode: python ; coding: utf-8 -*-
"""
Receta de PyInstaller para generar el ejecutable de MercaFácil.

PyInstaller hace dos trabajos que en un lenguaje compilado harían el compilador y el enlazador:
  1. COMPILA cada módulo .py a bytecode (.pyc), el "código objeto" de Python.
  2. ENLAZA: analiza los import, reúne el intérprete de Python, las bibliotecas
     (CustomTkinter, Lark, matplotlib...) y los recursos, y genera MercaFacil.exe.

Uso (desde la raíz del proyecto):
    pyinstaller empaquetado/MercaFacil.spec                     -> carpeta dist/MercaFacil (para el instalador)
    set MERCAFACIL_UN_ARCHIVO=1 && pyinstaller empaquetado/...  -> un solo dist/MercaFacil_portable.exe
"""
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

RAIZ = Path(SPECPATH).parent
UN_ARCHIVO = os.environ.get("MERCAFACIL_UN_ARCHIVO") == "1"

datos = [
    (str(RAIZ / "assets"), "assets"),
    (str(RAIZ / "mercafacil" / "lenguaje" / "gramatica.lark"), "mercafacil/lenguaje"),
]
manual = RAIZ / "docs" / "Manual_de_usuario.pdf"
if manual.exists():
    datos.append((str(manual), "docs"))
datos += collect_data_files("customtkinter")   # temas y recursos de CustomTkinter

a = Analysis(
    [str(RAIZ / "calculadora.py")],
    pathex=[str(RAIZ)],
    datas=datos,
    hiddenimports=["matplotlib.backends.backend_tkagg"],
    excludes=["PyQt5", "PyQt6", "PySide2", "PySide6", "IPython", "jupyter", "notebook", "pytest",
              "scipy", "pandas"],
    noarchive=False,
)
pyz = PYZ(a.pure)

comunes = dict(
    name="MercaFacil_portable" if UN_ARCHIVO else "MercaFacil",
    console=False,                          # aplicación de ventana: sin consola negra
    icon=str(RAIZ / "assets" / "icono.ico"),
    version=str(RAIZ / "empaquetado" / "version_info.txt"),
    upx=False,
)

if UN_ARCHIVO:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], **comunes)
else:
    exe = EXE(pyz, a.scripts, [], exclude_binaries=True, **comunes)
    coll = COLLECT(exe, a.binaries, a.datas, name="MercaFacil", upx=False)
