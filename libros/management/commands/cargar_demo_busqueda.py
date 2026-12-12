from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from libros.models import Libro


class Command(BaseCommand):
    help = "Agrega 16 libros ficticios para probar acentos, precios y paginación."

    @transaction.atomic
    def handle(self, *args, **options):
        temas = (
            "Ámbar", "Bruma", "Café", "Dunas", "Estación", "Faro", "Guía", "Horizonte",
            "Islas", "Jardín", "Kilómetro", "Lluvia", "Montañas", "Niebla", "Órbita", "Pájaros",
        )
        creados = 0
        for indice, tema in enumerate(temas):
            titulo = f"Crónicas de México · {tema}"
            autor = "Lucía Álvarez (demostración)"
            if Libro.objects.filter(titulo=titulo, autor=autor).exists():
                continue
            Libro.objects.create(
                titulo=titulo, autor=autor,
                descripcion=f"Libro ficticio de demostración sobre {tema.lower()}.",
                precio=Decimal(79 + 6 * indice),
            )
            creados += 1

        self.stdout.write(self.style.SUCCESS(f"Libros de búsqueda agregados: {creados}."))
