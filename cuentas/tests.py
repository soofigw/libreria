from datetime import date

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase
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


class PruebasSesion(TestCase):
    password = "Girasol!fosforo-489"

    @classmethod
    def setUpTestData(cls):
        cls.usuario = UsuarioPersonalizado.objects.create_user(
            username="lectora", password=cls.password
        )

    def test_pagina_login(self):
        respuesta = self.client.get(reverse("login"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "registration/login.html")

    def test_login_valido_redirige_e_inicia_sesion(self):
        respuesta = self.client.post(
            reverse("login"), {"username": self.usuario.username, "password": self.password}
        )
        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.usuario.pk))

    def test_login_incorrecto(self):
        respuesta = self.client.post(
            reverse("login"), {"username": self.usuario.username, "password": "incorrecta"}
        )
        self.assertTrue(respuesta.context["form"].non_field_errors())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_post_cierra_sesion_y_redirige(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(reverse("logout"))
        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_rechaza_get(self):
        self.client.force_login(self.usuario)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_exige_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        self.assertEqual(cliente.post(reverse("logout")).status_code, 403)
        self.assertIn("_auth_user_id", cliente.session)

    def test_navegacion_depende_de_la_sesion(self):
        visitante = self.client.get(reverse("inicio"))
        self.assertContains(visitante, "Iniciar sesión")
        self.assertContains(visitante, "Registrarse")
        self.assertNotContains(visitante, "Cerrar sesión")

        self.client.force_login(self.usuario)
        autenticado = self.client.get(reverse("inicio"))
        self.assertContains(autenticado, self.usuario.username)
        self.assertContains(autenticado, 'data-bs-toggle="dropdown"')
        self.assertContains(autenticado, "Cerrar sesión")
        self.assertNotContains(autenticado, "Registrarse")

    def test_registro_persiste_fecha_y_hash(self):
        respuesta = self.client.post(reverse("registro"), {
            "username": "nueva",
            "email": "nueva@example.org",
            "fecha_nacimiento": "2000-05-18",
            "password1": self.password,
            "password2": self.password,
        })
        self.assertRedirects(respuesta, reverse("login"))
        usuario = UsuarioPersonalizado.objects.get(username="nueva")
        self.assertEqual(usuario.fecha_nacimiento.isoformat(), "2000-05-18")
        self.assertEqual(usuario.email, "nueva@example.org")
        self.assertNotEqual(usuario.password, self.password)
        self.assertTrue(usuario.check_password(self.password))

    def test_registro_rechaza_contrasenas_invalidas(self):
        for primera, segunda in [(self.password, "diferente"), ("123", "123")]:
            with self.subTest(coinciden=primera == segunda):
                respuesta = self.client.post(reverse("registro"), {
                    "username": "intento",
                    "password1": primera,
                    "password2": segunda,
                })
                self.assertIn("password2", respuesta.context["form"].errors)
                self.assertFalse(UsuarioPersonalizado.objects.filter(username="intento").exists())
