from django.test import SimpleTestCase
from django.urls import resolve, reverse
from django.utils import timezone

from .views import AcercaDeView, InicioView


class PruebasPaginas(SimpleTestCase):
    def test_inicio_url_directa(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_inicio_reverse_y_plantilla(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertTemplateUsed(respuesta, "paginas/inicio.html")
        self.assertTemplateUsed(respuesta, "base.html")

    def test_inicio_html(self):
        self.assertContains(self.client.get("/"), "<h1>Bienvenida a la Librería</h1>", html=True)

    def test_inicio_resolve(self):
        ruta = resolve("/")
        self.assertEqual(ruta.url_name, "inicio")
        self.assertIs(ruta.func.view_class, InicioView)

    def test_acerca_de_url_directa(self):
        self.assertEqual(self.client.get("/acerca-de/").status_code, 200)

    def test_acerca_de_reverse_y_plantilla(self):
        respuesta = self.client.get(reverse("acerca_de"))
        self.assertTemplateUsed(respuesta, "paginas/acerca_de.html")
        self.assertTemplateUsed(respuesta, "base.html")

    def test_acerca_de_html(self):
        self.assertContains(
            self.client.get("/acerca-de/"), "<h1>Acerca de la Librería</h1>", html=True
        )

    def test_acerca_de_resolve(self):
        ruta = resolve("/acerca-de/")
        self.assertEqual(ruta.url_name, "acerca_de")
        self.assertIs(ruta.func.view_class, AcercaDeView)

    def test_pie_de_pagina_compartido(self):
        anio = timezone.localdate().year
        for nombre in ("inicio", "acerca_de"):
            with self.subTest(pagina=nombre):
                self.assertContains(
                    self.client.get(reverse(nombre)),
                    f'<footer class="pie py-4"><div class="container">'
                    f'© <time id="anio-pie">{anio}</time> Librería</div></footer>',
                    html=True,
                )
