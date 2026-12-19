"""Clase base de todas las pantallas."""
import customtkinter as ctk


class Vista(ctk.CTkFrame):
    titulo = "Vista"
    ayuda = ""          # frase corta que aparece bajo el título para guiar al usuario

    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.repo = app.repo

    def al_mostrar(self, **parametros) -> None:
        """Se llama cada vez que el usuario entra a la pantalla (para refrescar datos)."""

    def al_cambiar_tema(self) -> None:
        """Se llama cuando cambia el modo claro/oscuro (para redibujar gráficas)."""
