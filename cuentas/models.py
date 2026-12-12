from django.contrib.auth.models import AbstractUser
from django.db import models


class UsuarioPersonalizado(AbstractUser):
    fecha_nacimiento = models.DateField("fecha de nacimiento", blank=True, null=True)

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"
