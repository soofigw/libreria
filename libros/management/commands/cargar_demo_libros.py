from io import BytesIO
from secrets import token_urlsafe

from allauth.account.models import EmailAddress
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageDraw

from libros.models import Libro, Resena


LIBROS = (
    ("Atlas de la lluvia", "Inés Aranda", "Una cartógrafa reconstruye la historia de su pueblo a partir de mapas meteorológicos.", "#264538", "#f7ddb0"),
    ("Cuaderno de mareas", "Nora Salas", "Una bióloga escribe desde una estación costera que cambia con cada tormenta.", "#223e54", "#f0dfba"),
    ("El jardín de las horas", "Clara Solís", "Dos hermanas heredan un jardín y un calendario lleno de anotaciones sin firma.", "#673c45", "#ffe1ac"),
    ("La estación de los álamos", "Mateo Rivas", "El encargado de una estación escucha los recuerdos de quienes vuelven al valle.", "#60463b", "#fbdaa5"),
    ("Los mapas del silencio", "Julia Montes", "Una restauradora descubre mensajes escondidos en un archivo familiar.", "#373a5a", "#f3ddab"),
    ("Una ventana al norte", "Adrián Vega", "Un viajero escribe cartas desde una casa que mira a la sierra.", None, None),
)


def crear_portada(numero, titulo, autor, fondo, tinta):
    imagen = Image.new("RGB", (480, 640), fondo)
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rounded_rectangle((24, 24, 456, 616), radius=12, outline=tinta, width=2)
    dibujo.text((240, 78), autor, fill=tinta, anchor="mm", font_size=23)
    for indice in range(7):
        ancho = 40 + indice * 15
        alto = 90 + ((numero + indice) % 5) * 15
        caja = (240 - ancho, 300 - alto, 240 + ancho, 300 + alto)
        dibujo.ellipse(caja, outline=tinta, width=2)
    dibujo.text((240, 515), titulo, fill=tinta, anchor="mm", font_size=30)
    datos = BytesIO()
    imagen.save(datos, format="PNG")
    return ContentFile(datos.getvalue())


class Command(BaseCommand):
    help = "Carga libros y cuentas ficticias para una instalación local."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Los datos de demostración requieren DJANGO_DEBUG=True.")
        call_command("crear_grupos", stdout=self.stdout)
        usuarios = {}
        for rol, grupo in (
            ("autor", None), ("lector", None), ("catalogo", "Catálogo"),
            ("moderador", "Moderadores"),
        ):
            nombre = f"p12_demo_{rol}"
            correo = f"{nombre}@example.test"
            usuarios[rol], creado = get_user_model().objects.get_or_create(
                username=nombre, email=correo,
            )
            usuario = usuarios[rol]
            if usuario.is_staff or usuario.is_superuser:
                raise CommandError(f"La cuenta {nombre} tiene privilegios administrativos.")
            if creado:
                contrasena = token_urlsafe(18)
                usuario.set_password(contrasena)
                usuario.save(update_fields=["password"])
                self.stdout.write(f"{correo}  {contrasena}")
            EmailAddress.objects.get_or_create(
                user=usuario, email=correo, defaults={"verified": True, "primary": True},
            )
            if grupo:
                usuario.groups.add(Group.objects.get(name=grupo))

        for numero, (titulo, autor, descripcion, fondo, tinta) in enumerate(LIBROS, start=1):
            libro, _ = Libro.objects.get_or_create(
                titulo=titulo, autor=autor, defaults={"descripcion": descripcion},
            )
            if fondo and (not libro.portada or not libro.portada.storage.exists(libro.portada.name)):
                contenido = crear_portada(numero, titulo, autor, fondo, tinta)
                libro.portada.save(f"demo-p12-{numero}.png", contenido)
            if numero <= 3:
                Resena.objects.get_or_create(
                    libro=libro, autor=usuarios["autor"],
                    defaults={"texto": "Me gustó cómo el paisaje acompaña las decisiones de los personajes."},
                )
            if numero in {1, 4, 5}:
                Resena.objects.get_or_create(
                    libro=libro, autor=usuarios["lector"],
                    defaults={"texto": "El ritmo es pausado y deja espacio para imaginar cada escena."},
                )
        self.stdout.write(self.style.SUCCESS("Catálogo de demostración disponible en /libros/."))
