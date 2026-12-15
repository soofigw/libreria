from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import path

from libreria.urls import urlpatterns as rutas
from .models import Libro, Resena


def fallo(request):
    raise RuntimeError("detalle interno")


urlpatterns = [*rutas, path("fallo/", fallo)]


@override_settings(DEBUG=False, ROOT_URLCONF=__name__)
class SeguridadTests(TestCase):
    def test_archivos(self):
        for ruta in ("/.env", "/media/.env", "/manage.py", "/no-existe/"):
            self.assertContains(self.client.get(ruta), "Página no encontrada", status_code=404)

    @override_settings(ADMINS=[("Soporte", "soporte@example.test")])
    def test_error(self):
        self.client.raise_request_exception = False
        respuesta = self.client.get("/fallo/")
        self.assertContains(respuesta, "Volver al catálogo", status_code=500)
        self.assertNotContains(respuesta, "detalle interno", status_code=500)
        self.assertTrue(mail.outbox)

    def test_escape(self):
        libro = Libro.objects.create(titulo="Libro")
        autor = get_user_model().objects.create(username="autor")
        Resena.objects.create(libro=libro, autor=autor, texto="<script>alert(1)</script>")
        self.assertContains(self.client.get(libro.get_absolute_url()), "&lt;script&gt;")
