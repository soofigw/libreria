from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase

from .models import Libro, Resena


class CatalogoTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.libro = Libro.objects.create(titulo="Azul")
        self.autor = get_user_model().objects.create(username="lector")

    def test_consultas(self):
        for i in range(12):
            Libro.objects.create(titulo=f"Libro {i}")
            Resena.objects.create(libro=self.libro, autor=get_user_model().objects.create(username=str(i)))
        with self.assertNumQueries(2):
            self.assertContains(self.client.get(self.libro.get_absolute_url()), "Azul")
        with self.assertNumQueries(2):
            self.assertContains(self.client.get("/libros/"), "Azul")
        with self.assertNumQueries(0):
            self.assertContains(self.client.get("/libros/"), "Azul")

    def test_cambios(self):
        def lista():
            return self.client.get("/libros/?q=Azul")

        self.assertContains(lista(), "Sin puntuación")
        with self.captureOnCommitCallbacks(execute=True):
            r = Resena.objects.create(libro=self.libro, autor=self.autor, puntuacion=4)
        self.assertContains(lista(), "★★★★☆")
        r.puntuacion = 1
        r.save()
        self.assertContains(lista(), "★☆☆☆☆")
        r.delete()
        self.assertContains(lista(), "Sin puntuación")
        self.libro.titulo = "Rojo"
        self.libro.save()
        self.assertNotContains(lista(), ">Azul<")
        libro = Libro.objects.create(titulo="Azul nuevo")
        self.assertContains(lista(), "Azul nuevo")
        libro.delete()
        self.assertNotContains(lista(), "Azul nuevo")

    def test_admin_elimina_libro_y_resenas(self):
        from django.urls import reverse

        Resena.objects.create(libro=self.libro, autor=self.autor, puntuacion=5)
        self.assertContains(self.client.get("/libros/"), "★★★★★")
        self.autor.is_staff = self.autor.is_superuser = True
        self.autor.save()
        self.client.force_login(self.autor)
        url = reverse("admin:libros_libro_delete", args=[self.libro.pk])
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.client.post(url, {"post": "yes"}).status_code, 302)
        self.assertContains(self.client.get("/libros/"), "Todavía no hay libros")
