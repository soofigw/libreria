import re
from datetime import date
from urllib.parse import urlsplit

from allauth.account.models import EmailAddress
from django.core import mail

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import Client, TestCase, override_settings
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


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PruebasSesion(TestCase):
    password = "Girasol!fosforo-489"

    @classmethod
    def setUpTestData(cls):
        cls.usuario = UsuarioPersonalizado.objects.create_user(
            username="lectora", email="lectora@example.test", password=cls.password
        )

        EmailAddress.objects.create(user=cls.usuario, email=cls.usuario.email, verified=True, primary=True)

    def test_pagina_login(self):
        respuesta = self.client.get(reverse("account_login"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTemplateUsed(respuesta, "account/login.html")

    def test_login_valido_redirige_e_inicia_sesion(self):
        respuesta = self.client.post(
            reverse("account_login"), {"login": self.usuario.email, "password": self.password}
        )
        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertEqual(self.client.session["_auth_user_id"], str(self.usuario.pk))

    def test_login_incorrecto(self):
        respuesta = self.client.post(
            reverse("account_login"), {"login": self.usuario.email, "password": "incorrecta"}
        )
        self.assertTrue(respuesta.context["form"].non_field_errors())
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_post_cierra_sesion_y_redirige(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.post(reverse("account_logout"))
        self.assertRedirects(respuesta, reverse("inicio"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_get_confirma_y_cancelar_conserva_sesion(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("account_logout"))
        self.assertContains(respuesta, "Sí, cerrar sesión")
        self.assertContains(respuesta, f'href="{reverse("inicio")}">Cancelar</a>')
        self.assertEqual(self.client.get(reverse("inicio")).status_code, 200)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_exige_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        self.assertEqual(cliente.post(reverse("account_logout")).status_code, 403)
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
        respuesta = self.client.post(reverse("account_signup"), {
            "email": "nueva@example.org",
            "fecha_nacimiento": "2000-05-18",
            "password1": self.password,
            "password2": self.password,
        })
        self.assertRedirects(respuesta, reverse("account_email_verification_sent"))
        usuario = UsuarioPersonalizado.objects.get(email="nueva@example.org")
        self.assertEqual(usuario.fecha_nacimiento.isoformat(), "2000-05-18")
        self.assertEqual(usuario.email, "nueva@example.org")
        self.assertNotEqual(usuario.password, self.password)
        self.assertTrue(usuario.check_password(self.password))

    def test_registro_rechaza_contrasenas_invalidas(self):
        for primera, segunda in [(self.password, "diferente"), ("123", "123")]:
            with self.subTest(coinciden=primera == segunda):
                respuesta = self.client.post(reverse("account_signup"), {
                    "email": "intento@example.test",
                    "password1": primera,
                    "password2": segunda,
                })
                self.assertIn("password1" if primera == segunda else "password2", respuesta.context["form"].errors)
                self.assertFalse(UsuarioPersonalizado.objects.filter(email="intento@example.test").exists())


    def test_rechaza_login_por_username(self):
        respuesta = self.client.post(reverse("account_login"), {
            "login": self.usuario.username, "password": self.password,
        })
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_registro_sin_username_y_con_confirmacion_obligatoria(self):
        pagina = self.client.get(reverse("account_signup"))
        self.assertNotContains(pagina, 'name="username"')
        self.assertContains(pagina, 'name="fecha_nacimiento"')
        correo = "confirmar@example.test"
        self.client.post(reverse("account_signup"), {
            "email": correo, "password1": self.password, "password2": self.password,
        })
        usuario = UsuarioPersonalizado.objects.get(email=correo)
        self.assertTrue(usuario.username)
        self.assertFalse(EmailAddress.objects.get(user=usuario).verified)
        respuesta = self.client.post(reverse("account_login"), {
            "login": correo, "password": self.password,
        })
        self.assertRedirects(respuesta, reverse("account_email_verification_sent"))
        self.assertNotIn("_auth_user_id", self.client.session)
        url = self.ruta_del_correo(mail.outbox[0], "Confirma")
        self.assertContains(self.client.get(url), "Confirmar correo")
        self.client.post(url)
        self.assertTrue(EmailAddress.objects.get(user=usuario).verified)
        self.assertRedirects(self.client.post(reverse("account_login"), {
            "login": correo, "password": self.password,
        }), reverse("inicio"))

    def test_menu_y_cambio_de_contrasena(self):
        self.client.force_login(self.usuario)
        pagina = self.client.get(reverse("inicio"))
        for destino in ("account_change_password", "socialaccount_connections"):
            self.assertContains(pagina, reverse(destino))
        self.assertContains(self.client.get(reverse("socialaccount_connections")), "Cuentas conectadas")
        nueva = "Salvia!piedra-427"
        self.client.post(reverse("account_change_password"), {
            "oldpassword": self.password, "password1": nueva, "password2": nueva,
        })
        self.usuario.refresh_from_db()
        self.assertTrue(self.usuario.check_password(nueva))

    def test_botones_de_google_y_github(self):
        respuesta = self.client.get(reverse("account_login"))
        self.assertContains(respuesta, "Google")
        self.assertContains(respuesta, "GitHub")

    def test_recuperacion_completa_y_sin_enumeracion(self):
        url = reverse("account_reset_password")
        destino = reverse("account_reset_password_done")
        conocida = self.client.post(url, {"email": self.usuario.email}, follow=True)
        self.assertRedirects(conocida, destino)
        self.assertContains(conocida, "Revisa tu correo")
        self.assertEqual(len(mail.outbox), 1)
        desconocida = self.client.post(url, {"email": "desconocida@example.test"}, follow=True)
        self.assertRedirects(desconocida, destino)
        self.assertEqual(conocida.content, desconocida.content)
        self.assertEqual(len(mail.outbox), 1)
        enlace = self.ruta_del_correo(mail.outbox[0], "Restablece")
        pagina = self.client.get(enlace, follow=True)
        self.assertContains(pagina, "Restablecer contraseña")
        nueva = "Cedro!manzana-156"
        self.client.post(pagina.request["PATH_INFO"], {"password1": nueva, "password2": nueva})
        self.assertRedirects(self.client.post(reverse("account_login"), {
            "login": self.usuario.email, "password": nueva,
        }), reverse("inicio"))

    def ruta_del_correo(self, mensaje, asunto):
        self.assertIn(asunto, mensaje.subject)
        self.assertEqual(mensaje.message().get_content_type(), "multipart/alternative")
        self.assertEqual(mensaje.alternatives[0].mimetype, "text/html")
        enlace = re.search(r"https?://[^\s]+", mensaje.body).group()
        self.assertIn(enlace, mensaje.alternatives[0].content)
        return urlsplit(enlace).path
