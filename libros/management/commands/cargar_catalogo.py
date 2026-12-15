from django.core.management.base import BaseCommand

from libros.models import Libro
from .cargar_demo_libros import LIBROS, crear_portada


class Command(BaseCommand):
    help = "Carga cinco títulos ilustrados sin crear cuentas ni cambiar libros existentes."

    def handle(self, **options):
        for i, (titulo, autor, descripcion, fondo, tinta) in enumerate(LIBROS[:5], 1):
            if not Libro.objects.filter(titulo=titulo, autor=autor).exists():
                libro = Libro(titulo=titulo, autor=autor, descripcion=descripcion)
                libro.portada.save(f"catalogo-{i}.png", crear_portada(i, titulo, autor, fondo, tinta))
                self.stdout.write(titulo)
