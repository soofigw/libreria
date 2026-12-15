import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

from .validators import validar_portada


class Libro(models.Model):
    titulo = models.CharField("título", max_length=200)
    autor = models.CharField(max_length=150)
    descripcion = models.TextField("descripción")
    precio = models.DecimalField(
        max_digits=7, decimal_places=2, default=Decimal("149.00"),
        validators=[MinValueValidator(Decimal("10.00"))],
        help_text="Precio en MXN, con un mínimo de $10.00.",
    )
    portada = models.ImageField(upload_to="portadas/", blank=True, validators=[validar_portada])

    class Meta:
        indexes = [models.Index(fields=["titulo", "id"]), models.Index(fields=["precio"])]
        ordering = ["titulo", "pk"]

    def __str__(self):
        return self.titulo

    def get_absolute_url(self):
        return reverse("libros:detalle", args=[self.pk])

    @property
    def portada_url(self):
        if self.portada:
            return self.portada.url
        return static("libros/portada-generica.svg")


class Resena(models.Model):
    libro = models.ForeignKey(Libro, on_delete=models.CASCADE, related_name="resenas")
    autor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resenas")
    puntuacion = models.PositiveSmallIntegerField(
        "puntuación", null=True, blank=True, choices=[(i, "★" * i) for i in range(1, 6)],
    )
    texto = models.TextField("reseña", max_length=3000)
    creada = models.DateTimeField("fecha de publicación", auto_now_add=True)

    class Meta:
        verbose_name = "reseña"
        verbose_name_plural = "reseñas"
        ordering = ["creada", "pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(puntuacion__range=(1, 5)), name="puntuacion_valida"),
            models.UniqueConstraint(fields=["libro", "autor"], name="libros_resena_unica_por_autor"),
        ]

    def __str__(self):
        return f"{self.libro} · {self.autor}"


class Orden(models.Model):
    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        PAGADA = "pagada", "Pagada"
        EXPIRADA = "expirada", "Expirada"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    libro = models.ForeignKey(Libro, on_delete=models.SET_NULL, null=True)
    titulo_libro = models.CharField(max_length=200)
    importe = models.DecimalField(max_digits=7, decimal_places=2)
    moneda = models.CharField(max_length=3, default="mxn")
    estado = models.CharField(max_length=10, choices=Estado, default=Estado.PENDIENTE)
    creada = models.DateTimeField(auto_now_add=True)
    pagada = models.DateTimeField(null=True, blank=True)
    intento = models.UUIDField(default=uuid.uuid4, editable=False)
    inicio_intento = models.DateTimeField(default=timezone.now, editable=False)
    stripe_sesion_id = models.CharField(max_length=255, null=True, blank=True, unique=True)
    stripe_pago_id = models.CharField(max_length=255, null=True, blank=True, unique=True)

    class Meta:
        ordering = ["-creada", "-pk"]
        verbose_name_plural = "órdenes"
        constraints = [
            models.UniqueConstraint(fields=["usuario", "libro"], name="libros_orden_unica"),
        ]

    def __str__(self):
        return f"Orden {self.pk} · {self.titulo_libro}"

    @property
    def importe_centavos(self):
        return int(self.importe * 100)
