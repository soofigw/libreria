import logging
import uuid
from datetime import timedelta

import stripe
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe

from .models import Libro, Orden

logger = logging.getLogger(__name__)


def sesion_checkout(orden):
    if orden.stripe_sesion_id:
        return stripe.checkout.Session.retrieve(
            orden.stripe_sesion_id, api_key=settings.STRIPE_SECRET_KEY,
        )

    # Stripe puede eliminar claves de idempotencia a partir de las 24 horas.
    if timezone.now() - orden.inicio_intento >= timedelta(hours=23):
        return None

    return stripe.checkout.Session.create(
        api_key=settings.STRIPE_SECRET_KEY,
        idempotency_key=f"orden-{orden.intento}",
        mode="payment",
        adaptive_pricing={"enabled": False},
        payment_method_types=["card"],
        client_reference_id=str(orden.pk),
        metadata={"intento": str(orden.intento)},
        success_url=settings.LIBRERIA_URL + reverse("libros:compra_exitosa", args=[orden.pk]),
        cancel_url=settings.LIBRERIA_URL + reverse("libros:compra_cancelada", args=[orden.pk]),
        line_items=[{
            "price_data": {
                "currency": orden.moneda,
                "unit_amount": orden.importe_centavos,
                "product_data": {"name": orden.titulo_libro},
            },
            "quantity": 1,
        }],
    )


@login_required
@require_POST
def comprar(request, pk):
    libro = get_object_or_404(Libro, pk=pk)
    if not (
        settings.STRIPE_SECRET_KEY.startswith(("sk_test_", "rk_test_"))
        and settings.STRIPE_WEBHOOK_SECRET.startswith("whsec_")
    ):
        messages.error(request, "Los pagos de prueba aún no están configurados.")
        return redirect(libro)

    orden, _ = Orden.objects.get_or_create(
        usuario=request.user, libro=libro,
        defaults={"importe": libro.precio, "titulo_libro": libro.titulo},
    )
    with transaction.atomic():
        orden = Orden.objects.select_for_update().get(pk=orden.pk)
        if orden.estado == Orden.Estado.PAGADA:
            return redirect(libro)

        if orden.estado == Orden.Estado.EXPIRADA:
            orden.intento = uuid.uuid4()
            orden.inicio_intento = timezone.now()
            orden.estado = Orden.Estado.PENDIENTE
            orden.stripe_sesion_id = None
            orden.importe = libro.precio
            orden.titulo_libro = libro.titulo
            orden.save(update_fields=[
                "intento", "inicio_intento", "estado", "stripe_sesion_id", "importe", "titulo_libro",
            ])

        try:
            sesion = sesion_checkout(orden)
        except stripe.StripeError:
            logger.warning("Stripe no respondió correctamente para la orden %s", orden.pk)
            messages.error(request, "No pudimos abrir Stripe. Inténtalo de nuevo.")
            return redirect(libro)

        if sesion is None:
            messages.error(request, "No pudimos verificar el intento anterior. Contacta con la Librería.")
            return redirect("libros:mis_compras")

        if not orden.stripe_sesion_id:
            orden.stripe_sesion_id = sesion.id
            orden.save(update_fields=["stripe_sesion_id"])

        if sesion.status == "open" and sesion.url:
            return redirect(sesion.url)

        if sesion.status == "expired" and sesion.payment_status == "unpaid":
            orden.estado = Orden.Estado.EXPIRADA
            orden.save(update_fields=["estado"])

    return redirect("libros:compra_exitosa", pk=orden.pk)


@login_required
@require_safe
def mis_compras(request):
    ordenes = Orden.objects.filter(usuario=request.user).select_related("libro")
    return render(request, "libros/mis_compras.html", {"ordenes": ordenes})


@login_required
@require_safe
def resultado_compra(request, pk, cancelada=False):
    orden = get_object_or_404(Orden.objects.filter(usuario=request.user), pk=pk)
    return render(request, "libros/resultado_compra.html", {"orden": orden, "cancelada": cancelada})


def enviar_confirmacion(orden_pk):
    orden = Orden.objects.select_related("usuario").get(pk=orden_pk)
    if not orden.usuario.email:
        return
    contexto = {"orden": orden}
    correo = EmailMultiAlternatives(
        subject=f"Librería · Compra confirmada #{orden.pk}",
        body=render_to_string("libros/email/compra.txt", contexto),
        to=[orden.usuario.email],
    )
    correo.attach_alternative(render_to_string("libros/email/compra.html", contexto), "text/html")
    try:
        correo.send()
    except Exception:
        logger.error("No se pudo enviar la confirmación de la orden %s", orden_pk)


@csrf_exempt
@require_POST
def webhook_stripe(request):
    if not settings.STRIPE_WEBHOOK_SECRET.startswith("whsec_"):
        return HttpResponse(status=503)

    try:
        evento = stripe.Webhook.construct_event(
            request.body, request.headers.get("Stripe-Signature", ""), settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse(status=400)

    tipo = evento.get("type")
    if evento.get("livemode") is not False or tipo not in {
        "checkout.session.completed", "checkout.session.expired",
    }:
        return HttpResponse()

    sesion = (evento.get("data") or {}).get("object")
    if not sesion:
        return HttpResponse(status=400)
    sesion_id = sesion.get("id")
    if not sesion_id or sesion.get("object") != "checkout.session":
        return HttpResponse(status=400)

    with transaction.atomic():
        orden = Orden.objects.select_for_update().filter(stripe_sesion_id=sesion_id).first()
        if orden is None:
            return HttpResponse()

        if (
            sesion.get("livemode") is not False or sesion.get("mode") != "payment"
            or sesion.get("client_reference_id") != str(orden.pk)
            or (sesion.get("metadata") or {}).get("intento") != str(orden.intento)
            or sesion.get("amount_total") != orden.importe_centavos
            or sesion.get("currency") != orden.moneda
        ):
            return HttpResponse(status=400)

        if orden.estado == Orden.Estado.PAGADA:
            return HttpResponse()

        if tipo == "checkout.session.expired":
            if sesion.get("status") == "expired" and sesion.get("payment_status") == "unpaid":
                orden.estado = Orden.Estado.EXPIRADA
                orden.save(update_fields=["estado"])
        elif (
            orden.estado == Orden.Estado.PENDIENTE and sesion.get("status") == "complete"
            and sesion.get("payment_status") == "paid"
            and isinstance(sesion.get("payment_intent"), str)
            and sesion["payment_intent"].startswith("pi_")
        ):
            orden.estado = Orden.Estado.PAGADA
            orden.pagada = timezone.now()
            orden.stripe_pago_id = sesion["payment_intent"]
            orden.save(update_fields=["estado", "pagada", "stripe_pago_id"])
            transaction.on_commit(lambda: enviar_confirmacion(orden.pk))

    return HttpResponse()
