from io import BytesIO, StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.forms import modelform_factory
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import Libro, Resena


class LibrosTests(TestCase):
    datos_libro = {"titulo": "Libro nuevo", "autor": "A. Prueba", "descripcion": "Descripción"}

    @classmethod
    def setUpTestData(cls):
        call_command("crear_grupos", stdout=StringIO())
        usuario = get_user_model()
        cls.autor = usuario.objects.create_user("autor")
        cls.lector = usuario.objects.create_user("lector")
        cls.catalogo = usuario.objects.create_user("catalogo")
        cls.moderador = usuario.objects.create_user("moderador")
        cls.catalogo.groups.add(Group.objects.get(name="Catálogo"))
        cls.moderador.groups.add(Group.objects.get(name="Moderadores"))
        cls.libro = Libro.objects.create(titulo="Libro de prueba", autor="A. Prueba", descripcion="Resumen")
        cls.resena = Resena.objects.create(libro=cls.libro, autor=cls.autor, texto="Mi reseña")

    def setUp(self):
        # Django rolls back database changes between tests, but not cached pages.
        cache.clear()

    def url(self, nombre, pk=None):
        return reverse(f"libros:{nombre}", args=[pk] if pk is not None else [])

    def test_relaciones(self):
        self.assertEqual(self.libro.resenas.get(), self.resena)
        self.assertEqual(self.autor.resenas.get(), self.resena)
        self.assertEqual(self.resena.libro, self.libro)

    def test_resena_duplicada_genera_integrity_error(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Resena.objects.create(libro=self.libro, autor=self.autor, texto="Duplicada")
        Resena.objects.create(libro=self.libro, autor=self.lector, texto="Otra cuenta")
        otro_libro = Libro.objects.create(**self.datos_libro)
        Resena.objects.create(libro=otro_libro, autor=self.autor, texto="Otro libro")
        self.assertEqual(Resena.objects.count(), 3)

    def test_lista_y_detalle_con_portada_generica(self):
        for url in (self.url("lista"), self.libro.get_absolute_url()):
            respuesta = self.client.get(url)
            self.assertContains(respuesta, self.libro.titulo)
            self.assertContains(respuesta, "portada-generica.svg")
        self.assertContains(respuesta, self.resena.texto)

    def archivo_portada(self, nombre="portada.png", tamanio=(24, 32)):
        datos = BytesIO()
        Image.new("RGB", tamanio).save(datos, "PNG")
        return SimpleUploadedFile(nombre, datos.getvalue(), content_type="image/png")

    def test_portadas_invalidas(self):
        formulario = modelform_factory(Libro, fields=tuple(self.datos_libro) + ("portada",))
        grande = self.archivo_portada()
        grande.size = 5 * 1024 * 1024 + 1
        for portada in (
            grande, self.archivo_portada("falsa.jpg"), self.archivo_portada(tamanio=(4097, 16)),
            SimpleUploadedFile("rota.png", b"no es una imagen"),
        ):
            with self.subTest(portada=portada.name, tamanio=portada.size):
                form = formulario(self.datos_libro, {"portada": portada})
                self.assertFalse(form.is_valid())
                self.assertIn("portada", form.errors)

    def test_catalogo_puede_agregar_libro_con_portada(self):
        self.client.force_login(self.catalogo)
        with TemporaryDirectory() as directorio, override_settings(MEDIA_ROOT=directorio):
            respuesta = self.client.post(self.url("agregar"), {
                **self.datos_libro, "portada": self.archivo_portada(),
            })
            libro = Libro.objects.get(titulo=self.datos_libro["titulo"])
            self.assertRedirects(respuesta, libro.get_absolute_url())
            self.assertContains(self.client.get(libro.get_absolute_url()), libro.portada.url)
            self.assertTrue(libro.portada.storage.exists(libro.portada.name))

    def test_catalogo_puede_editar_libro(self):
        self.client.force_login(self.catalogo)
        respuesta = self.client.post(self.url("editar", self.libro.pk), self.datos_libro)
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        self.libro.refresh_from_db()
        self.assertEqual(self.libro.titulo, self.datos_libro["titulo"])

    def test_catalogo_puede_eliminar_libro_por_post(self):
        self.client.force_login(self.catalogo)
        url = self.url("eliminar", self.libro.pk)
        self.assertContains(self.client.get(url), "Confirmar eliminación")
        self.assertTrue(Libro.objects.filter(pk=self.libro.pk).exists())
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertRedirects(self.client.post(url), self.url("lista"))
        self.assertFalse(Libro.objects.filter(pk=self.libro.pk).exists())
        self.assertFalse(Resena.objects.filter(pk=self.resena.pk).exists())

    def test_lector_recibe_403_en_operaciones_de_catalogo(self):
        self.client.force_login(self.lector)
        for url in (self.url("agregar"), self.url("editar", self.libro.pk), self.url("eliminar", self.libro.pk)):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), "Acceso denegado", status_code=403)
                self.assertEqual(self.client.post(url, self.datos_libro).status_code, 403)

    def test_autenticacion_y_publicacion_de_resena(self):
        url = self.url("publicar_resena", self.libro.pk)
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.lector)
        self.assertRedirects(self.client.post(url, {"texto": "Nueva", "autor": self.autor.pk}), self.libro.get_absolute_url())
        self.assertEqual(self.lector.resenas.get().texto, "Nueva")
        self.assertContains(self.client.post(url, {"texto": "Duplicada"}), "Ya publicaste")

    def test_autor_puede_editar_resena(self):
        self.client.force_login(self.autor)
        respuesta = self.client.post(self.url("editar_resena", self.resena.pk), {"texto": "Editada"})
        self.assertRedirects(respuesta, self.libro.get_absolute_url())
        self.resena.refresh_from_db()
        self.assertEqual(self.resena.texto, "Editada")

    def test_autor_y_moderador_pueden_eliminar_resena(self):
        for usuario in (self.autor, self.moderador):
            with self.subTest(usuario=usuario):
                resena = Resena.objects.create(libro=self.libro, autor=self.lector, texto="Reseña adicional")
                objetivo = self.resena if usuario == self.autor else resena
                self.client.force_login(usuario)
                url = self.url("eliminar_resena", objetivo.pk)
                self.assertContains(self.client.get(url), "Confirmar eliminación")
                self.assertTrue(Resena.objects.filter(pk=objetivo.pk).exists())
                self.assertEqual(self.client.delete(url).status_code, 405)
                self.assertRedirects(self.client.post(url), self.libro.get_absolute_url())
                self.assertFalse(Resena.objects.filter(pk=objetivo.pk).exists())
                Resena.objects.filter(pk=resena.pk).delete()

    def test_lector_y_moderador_no_pueden_editar_resenas_ajenas(self):
        url = self.url("editar_resena", self.resena.pk)
        for usuario in (self.lector, self.moderador):
            self.client.force_login(usuario)
            self.assertEqual(self.client.get(url).status_code, 403)
            self.assertEqual(self.client.post(url, {"texto": "Cambio"}).status_code, 403)

    def test_lector_no_puede_eliminar_resena_ajena(self):
        self.client.force_login(self.lector)
        url = self.url("eliminar_resena", self.resena.pk)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url).status_code, 403)
        self.assertTrue(Resena.objects.filter(pk=self.resena.pk).exists())

    def test_eliminacion_requiere_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        for usuario, url in (
            (self.catalogo, self.url("eliminar", self.libro.pk)),
            (self.autor, self.url("eliminar_resena", self.resena.pk)),
        ):
            cliente.force_login(usuario)
            self.assertEqual(cliente.post(url).status_code, 403)

    def test_visibilidad_de_botones(self):
        for usuario, acciones in (
            (self.autor, {"Editar reseña", "Eliminar reseña"}),
            (self.lector, set()),
            (self.moderador, {"Eliminar reseña"}),
            (self.catalogo, {"Editar libro", "Eliminar libro"}),
        ):
            with self.subTest(usuario=usuario):
                self.client.force_login(usuario)
                detalle = self.client.get(self.libro.get_absolute_url())
                for accion in ("Editar reseña", "Eliminar reseña", "Editar libro", "Eliminar libro"):
                    comprobacion = self.assertContains if accion in acciones else self.assertNotContains
                    comprobacion(detalle, accion)
                lista = self.client.get(self.url("lista"))
                comprobacion = self.assertContains if usuario == self.catalogo else self.assertNotContains
                comprobacion(lista, "Agregar libro")

    def test_crear_grupos_es_idempotente(self):
        for _ in range(2):
            call_command("crear_grupos", stdout=StringIO())
        grupos = Group.objects.filter(name__in=["Catálogo", "Moderadores"])
        self.assertEqual(grupos.count(), 2)
        self.assertCountEqual(
            grupos.get(name="Catálogo").permissions.values_list("codename", flat=True),
            ("add_libro", "change_libro", "delete_libro"),
        )
        self.assertEqual(
            list(grupos.get(name="Moderadores").permissions.values_list("codename", flat=True)),
            ["delete_resena"],
        )
