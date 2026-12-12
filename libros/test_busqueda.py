from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Libro


class BusquedaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.libro = Libro.objects.create(titulo="México histórico", autor="Ángela Pérez", precio=89)
        cls.otro = Libro.objects.create(titulo="Un viaje", autor="Esteban", precio=159)

    def setUp(self):
        self.url = reverse("libros:lista")

    def test_busca_por_titulo_o_autor_sin_mayusculas_ni_acentos(self):
        for consulta in ("MEXICO", "mèxico", "ANGELA PEREZ"):
            with self.subTest(consulta=consulta):
                respuesta = self.client.get(self.url, {"q": consulta})
                self.assertEqual(list(respuesta.context["libros"]), [self.libro])

    def test_precio_maximo_es_opcional_e_inclusivo(self):
        self.assertEqual(list(self.client.get(self.url, {"precio_max": "89"}).context["libros"]), [self.libro])
        self.assertEqual(self.client.get(self.url).context["paginator"].count, 2)
        self.assertContains(self.client.get(self.url, {"precio_max": "0"}), "No se encontraron libros")

    def test_precio_invalido_muestra_error(self):
        for precio in ("-1", "abc", "3.1416"):
            with self.subTest(precio=precio):
                respuesta = self.client.get(self.url, {"precio_max": precio})
                self.assertIn("precio_max", respuesta.context["busqueda"].errors)
                self.assertContains(respuesta, "Corrige los filtros")

    def test_paginacion_estable_conserva_consulta_y_precio(self):
        for _ in range(14):
            Libro.objects.create(titulo="Café", autor="Demostración", precio=Decimal("100.00"))
        parametros = {"q": "cafe", "precio_max": "120"}
        primera = self.client.get(self.url, parametros)
        segunda = self.client.get(self.url, {**parametros, "page": 2})
        self.assertContains(primera, 'href="?q=cafe&amp;precio_max=120&amp;page=2"')
        self.assertContains(segunda, 'href="?q=cafe&amp;precio_max=120&amp;page=1"')
        ids = [libro.pk for pagina in (primera, segunda) for libro in pagina.context["libros"]]
        self.assertEqual(ids, sorted(set(ids)))
        self.assertEqual(len(ids), 14)

    def test_datos_de_demostracion_son_aditivos_y_repetibles(self):
        call_command("cargar_demo_busqueda")
        call_command("cargar_demo_busqueda")
        self.assertEqual(Libro.objects.count(), 18)
        respuesta = self.client.get(self.url, {"q": "cronicas de mexico", "page": 2})
        self.assertEqual(len(respuesta.context["libros"]), 4)
