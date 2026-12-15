from django.apps import AppConfig


class LibrosConfig(AppConfig):
    name = "libros"

    def ready(self):
        from . import catalogo  # Register model signals for admin and commands.
