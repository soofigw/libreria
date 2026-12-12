from datetime import date

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import UsuarioCambioForm, UsuarioCreacionForm
from .models import UsuarioPersonalizado


class UsuarioTests(TestCase):
    password = "Prueba-Libreria-2026!"

    def test_modelo_configurado_y_motor_postgresql(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "cuentas.UsuarioPersonalizado")
        self.assertIs(get_user_model(), UsuarioPersonalizado)
        self.assertEqual(connection.vendor, "postgresql")

    def test_usuario_y_hash_de_contrasena(self):
        usuario = UsuarioPersonalizado.objects.create_user("lectora", password=self.password)
        usuario.refresh_from_db()
        self.assertFalse(usuario.is_staff)
        self.assertNotEqual(usuario.password, self.password)
        self.assertTrue(usuario.check_password(self.password))

    def test_superusuario(self):
        usuario = UsuarioPersonalizado.objects.create_superuser("admin", password=self.password)
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.is_superuser)
        self.assertTrue(usuario.check_password(self.password))

    def test_formulario_creacion_guarda_fecha(self):
        form = UsuarioCreacionForm(data={
            "username": "nueva",
            "email": "nueva@example.test",
            "fecha_nacimiento": "2002-03-04",
            "password1": self.password,
            "password2": self.password,
        })
        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save()
        usuario.refresh_from_db()
        self.assertEqual(usuario.fecha_nacimiento, date(2002, 3, 4))
        self.assertTrue(usuario.check_password(self.password))

    def test_formulario_creacion_admite_fecha_vacia(self):
        form = UsuarioCreacionForm(data={
            "username": "sin_fecha",
            "password1": self.password,
            "password2": self.password,
        })
        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save()
        usuario.refresh_from_db()
        self.assertIsNone(usuario.fecha_nacimiento)

    def test_formulario_creacion_rechaza_fecha_y_contrasenas_invalidas(self):
        form = UsuarioCreacionForm(data={
            "username": "invalida",
            "fecha_nacimiento": "2026-02-30",
            "password1": self.password,
            "password2": "Distinta-libreria-2026!",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("fecha_nacimiento", form.errors)
        self.assertIn("password2", form.errors)

    def test_formulario_cambio_guarda_fecha_y_conserva_contrasena(self):
        usuario = UsuarioPersonalizado.objects.create_user("lectora", password=self.password)
        form = UsuarioCambioForm(instance=usuario, data={
            "username": usuario.username,
            "email": "lectora@example.test",
            "date_joined": usuario.date_joined,
            "fecha_nacimiento": "2001-08-09",
            "is_active": True,
        })
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        usuario.refresh_from_db()
        self.assertEqual(usuario.fecha_nacimiento, date(2001, 8, 9))
        self.assertTrue(usuario.check_password(self.password))


class AdministracionUsuariosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.administrador = UsuarioPersonalizado.objects.create_superuser("admin_local")
        cls.lectora = UsuarioPersonalizado.objects.create_user(
            "lectora", fecha_nacimiento=date(2002, 3, 4)
        )

    def setUp(self):
        self.client.force_login(self.administrador)

    def test_lista_muestra_usuarios_y_columna(self):
        response = self.client.get(reverse("admin:cuentas_usuariopersonalizado_changelist"))
        self.assertContains(response, "admin_local")
        self.assertContains(response, "lectora")
        self.assertContains(response, "column-fecha_nacimiento")

    def test_creacion_desde_admin(self):
        response = self.client.post(reverse("admin:cuentas_usuariopersonalizado_add"), {
            "username": "nueva",
            "email": "nueva@example.test",
            "fecha_nacimiento": "2000-11-12",
            "password1": "Prueba-Admin-2026!",
            "password2": "Prueba-Admin-2026!",
            "_save": "Guardar",
        })
        self.assertEqual(response.status_code, 302, response.context)
        self.assertEqual(
            UsuarioPersonalizado.objects.get(username="nueva").fecha_nacimiento, date(2000, 11, 12)
        )

    def test_edicion_desde_admin(self):
        url = reverse("admin:cuentas_usuariopersonalizado_change", args=[self.lectora.pk])
        fecha_alta = timezone.localtime(self.lectora.date_joined)
        response = self.client.post(url, {
            "date_joined_0": fecha_alta.date().isoformat(),
            "date_joined_1": fecha_alta.strftime("%H:%M:%S"),
            "username": self.lectora.username,
            "fecha_nacimiento": "2003-05-06",
            "is_active": "on",
            "_save": "Guardar",
        })
        self.assertEqual(response.status_code, 302, response.context)
        self.lectora.refresh_from_db()
        self.assertEqual(self.lectora.fecha_nacimiento, date(2003, 5, 6))
