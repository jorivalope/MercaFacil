"""
MercaFácil - Calculadora comercial para minimercados.

Punto de entrada del programa. Ejecutar:
    python calculadora.py

Este archivo es el que PyInstaller convierte en MercaFacil.exe.
"""
import logging
import sys
import traceback


def configurar_registro():
    from mercafacil.config import RUTA_LOG
    logging.basicConfig(filename=str(RUTA_LOG), level=logging.WARNING, encoding="utf-8",
                        format="%(asctime)s %(levelname)s %(message)s")


def main():
    configurar_registro()
    from mercafacil.config import RUTA_BD
    from mercafacil.datos.db import conectar
    from mercafacil.datos.repositorio import Repositorio
    from mercafacil.ui.app import App

    repo = Repositorio(conectar(RUTA_BD))
    app = App(repo)
    app.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:  # noqa: BLE001
        # Si algo falla ANTES de que la ventana exista (por ejemplo, la base de datos está
        # dañada), se muestra un mensaje en lugar de que el programa desaparezca sin explicación.
        detalle = traceback.format_exc()
        logging.getLogger("mercafacil").critical(detalle)
        try:
            from tkinter import Tk, messagebox
            raiz = Tk()
            raiz.withdraw()
            messagebox.showerror("MercaFácil no pudo iniciar",
                                 "Ocurrió un problema al iniciar el programa.\n\n" + detalle[-800:])
            raiz.destroy()
        except Exception:  # noqa: BLE001
            print(detalle, file=sys.stderr)
        sys.exit(1)
