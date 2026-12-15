import hashlib
import hmac
import json
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.db import close_old_connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse

from .models import Libro, Orden

CLAVE_PRUEBA = "sk_test_" + "local_ficticia"
FIRMA_PRUEBA = "whsec_" + "local_ficticia"
SESION = SimpleNamespace(id="cs_test_local", status="open", url="https://checkout.stripe.com/prueba")


@override_settings(STRIPE_SECRET_KEY=CLAVE_PRUEBA, STRIPE_WEBHOOK_SECRET=FIRMA_PRUEBA)
class PagosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        usuarios = get_user_model().objects
        cls.lectora = usuarios.create_user("lectora", email="lectora@example.test")
        cls.otra = usuarios.create_user("otra")
        cls.libro = Libro.objects.create(titulo="Océano", autor="Ángela", precio=Decimal("123.45"))

    def setUp(self):
        self.compra = reverse("libros:comprar", args=[self.libro.pk])
        self.webhook = reverse("libros:webhook_stripe")
        self.client.force_login(self.lectora)

    def orden(self, estado=Orden.Estado.PENDIENTE, usuario=None):
        return Orden.objects.create(
            usuario=usuario or self.lectora, libro=self.libro, titulo_libro=self.libro.titulo,
            importe=self.libro.precio, estado=estado, stripe_sesion_id=SESION.id,
        )

    def evento(self, orden, *, firmar=True, tipo="checkout.session.completed", **cambios):
        sesion = {
            "id": SESION.id,
            "object": "checkout.session",
            "livemode": False,
            "mode": "payment",
            "status": "complete",
            "payment_status": "paid",
            "payment_intent": "pi_local",
            "client_reference_id": str(orden.pk),
            "metadata": {"intento": str(orden.intento)},
            "amount_total": 12345,
            "currency": "mxn",
        }
        sesion.update(cambios)
        cuerpo = json.dumps({
            "object": "event", "id": "evt_local", "type": tipo,
            "livemode": False, "data": {"object": sesion},
        })
        fecha = int(time.time())
        clave = FIRMA_PRUEBA if firmar else "firma_incorrecta"
        firma = hmac.new(clave.encode(), f"{fecha}.{cuerpo}".encode(), hashlib.sha256).hexdigest()
        return self.client.post(
            self.webhook, cuerpo, content_type="application/json",
            HTTP_STRIPE_SIGNATURE=f"t={fecha},v1={firma}",
        )

    def test_evento_incompleto(self):
        with patch("libros.pagos.stripe.Webhook.construct_event", return_value={
            "type": "checkout.session.completed", "livemode": False,
        }):
            self.assertEqual(self.client.post(self.webhook).status_code, 400)

    def test_compra_requiere_autenticacion(self):
        self.client.logout()
        respuesta = self.client.post(self.compra)
        self.assertRedirects(respuesta, f"{reverse('account_login')}?next={self.compra}")
        self.assertFalse(Orden.objects.exists())

    @patch("libros.pagos.stripe.checkout.Session.create", return_value=SESION)
    def test_checkout_crea_orden_con_precio_del_catalogo(self, crear):
        respuesta = self.client.post(self.compra, {"precio": "0.01", "moneda": "usd"})
        self.assertRedirects(respuesta, SESION.url, fetch_redirect_response=False)
        orden = Orden.objects.get()
        self.assertEqual(orden.usuario, self.lectora)
        self.assertEqual(orden.importe, self.libro.precio)
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)
        self.assertEqual(orden.stripe_sesion_id, SESION.id)
        datos = crear.call_args.kwargs
        self.assertEqual(datos["line_items"][0]["price_data"]["unit_amount"], 12345)
        self.assertEqual(datos["line_items"][0]["price_data"]["currency"], "mxn")
        self.assertEqual(datos["metadata"]["intento"], str(orden.intento))

    @override_settings(STRIPE_SECRET_KEY="sk_" + "live_ficticia")
    @patch("libros.pagos.stripe.checkout.Session.create")
    def test_clave_activa_no_puede_crear_orden(self, crear):
        self.client.post(self.compra)
        self.assertFalse(Orden.objects.exists())
        crear.assert_not_called()

    @patch("libros.pagos.stripe.checkout.Session.create")
    def test_libro_pagado_no_genera_otra_sesion(self, crear):
        self.orden(Orden.Estado.PAGADA)
        self.assertRedirects(self.client.post(self.compra), self.libro.get_absolute_url())
        self.assertEqual(Orden.objects.count(), 1)
        crear.assert_not_called()

    @patch("libros.pagos.stripe.checkout.Session.retrieve", return_value=SESION)
    def test_reintento_usa_sesion_pendiente(self, recuperar):
        self.orden()
        respuesta = self.client.post(self.compra)
        self.assertRedirects(respuesta, SESION.url, fetch_redirect_response=False)
        self.assertEqual(Orden.objects.count(), 1)
        recuperar.assert_called_once_with(SESION.id, api_key=CLAVE_PRUEBA)

    def test_webhook_confirma_pago_y_envia_un_correo_por_reenvios(self):
        orden = self.orden()
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.evento(orden).status_code, 200)
            self.assertEqual(self.evento(orden).status_code, 200)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PAGADA)
        self.assertEqual(orden.stripe_pago_id, "pi_local")
        self.assertIsNotNone(orden.pagada)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.lectora.email])
        self.assertIn(self.libro.titulo, mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].alternatives[0].mimetype, "text/html")

    def test_webhook_rechaza_firma_invalida(self):
        orden = self.orden()
        self.assertEqual(self.evento(orden, firmar=False).status_code, 400)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)

    def test_webhook_rechaza_importe_moneda_o_referencia_incorrectos(self):
        orden = self.orden()
        for cambios in (
            {"amount_total": 1}, {"currency": "usd"}, {"client_reference_id": "0"},
            {"metadata": {"intento": "anterior"}}, {"livemode": True}, {"mode": "subscription"},
        ):
            with self.subTest(cambios=cambios):
                self.assertEqual(self.evento(orden, **cambios).status_code, 400)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)

    def test_pago_no_confirmado_o_rechazado_sigue_pendiente(self):
        orden = self.orden()
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.evento(orden, payment_status="unpaid").status_code, 200)
            self.assertEqual(self.evento(orden, tipo="payment_intent.payment_failed").status_code, 200)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)
        self.assertFalse(mail.outbox)

    @patch("libros.pagos.stripe.checkout.Session.create", return_value=SESION)
    def test_expiracion_permite_otro_intento(self, crear):
        orden = self.orden()
        self.assertEqual(self.evento(
            orden, tipo="checkout.session.expired", status="expired", payment_status="unpaid",
        ).status_code, 200)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.EXPIRADA)
        intento_anterior = orden.intento
        self.client.post(self.compra)
        orden.refresh_from_db()
        self.assertNotEqual(orden.intento, intento_anterior)
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)
        crear.assert_called_once()

    def test_pagina_de_exito_y_cancelacion_no_cambian_estado(self):
        orden = self.orden()
        for ruta in ("compra_exitosa", "compra_cancelada"):
            respuesta = self.client.get(reverse(f"libros:{ruta}", args=[orden.pk]))
            self.assertContains(respuesta, "Pendiente")
        orden.refresh_from_db()
        self.assertEqual(orden.estado, Orden.Estado.PENDIENTE)

    def test_mis_compras_y_resultado_son_privados(self):
        ajena = self.orden(usuario=self.otra)
        respuesta = self.client.get(reverse("libros:mis_compras"))
        self.assertNotContains(respuesta, self.libro.titulo)
        self.assertEqual(self.client.get(reverse("libros:compra_exitosa", args=[ajena.pk])).status_code, 404)
        ajena.usuario = self.lectora
        ajena.save(update_fields=["usuario"])
        self.assertContains(self.client.get(reverse("libros:mis_compras")), self.libro.titulo)

    def test_detalle_identifica_libro_comprado_solo_para_su_duena(self):
        self.orden(Orden.Estado.PAGADA)
        self.assertContains(self.client.get(self.libro.get_absolute_url()), "Ya lo compraste")
        self.client.force_login(self.otra)
        self.assertNotContains(self.client.get(self.libro.get_absolute_url()), "Ya lo compraste")


@override_settings(STRIPE_SECRET_KEY=CLAVE_PRUEBA, STRIPE_WEBHOOK_SECRET=FIRMA_PRUEBA)
class ComprasConcurrentesTests(TransactionTestCase):
    @patch("libros.pagos.stripe.checkout.Session.retrieve", return_value=SESION)
    @patch("libros.pagos.stripe.checkout.Session.create", return_value=SESION)
    def test_dos_solicitudes_comparten_orden_y_sesion(self, crear, recuperar):
        usuario = get_user_model().objects.create_user("lectora")
        libro = Libro.objects.create(titulo="Océano", autor="Ángela")
        espera = Barrier(2)

        def comprar():
            try:
                cliente = Client()
                cliente.force_login(usuario)
                espera.wait(timeout=10)
                return cliente.post(reverse("libros:comprar", args=[libro.pk])).url
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as ejecutor:
            respuestas = [ejecutor.submit(comprar) for _ in range(2)]
            self.assertEqual([respuesta.result() for respuesta in respuestas], [SESION.url, SESION.url])

        self.assertEqual(Orden.objects.count(), 1)
        crear.assert_called_once()
        recuperar.assert_called_once()
