from hashlib import sha256
from uuid import uuid4

from django.core.cache import cache
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Libro, Resena


@receiver(post_save, sender=Libro)
@receiver(post_save, sender=Resena)
@receiver(post_delete, sender=Libro)
@receiver(post_delete, sender=Resena)
def invalidar_catalogo(**kwargs):
    cache.delete("catalogo:version")
    transaction.on_commit(lambda: cache.delete("catalogo:version"))


def pagina_catalogo(vista, queryset, limite, paginar):
    version = cache.get_or_set("catalogo:version", lambda: uuid4().hex, None)
    filtros = repr((vista.busqueda.cleaned_data, vista.request.GET.get("page"), limite))
    clave = f"catalogo:{version}:{sha256(filtros.encode()).hexdigest()}"
    datos = cache.get(clave)
    if datos is None:
        paginador, pagina, filas, _ = paginar(queryset, limite)
        datos = paginador.count, pagina.number, list(filas)
        cache.set(clave, datos, 300)
    total, numero, filas = datos
    paginador = vista.get_paginator(queryset, limite)
    paginador.count = total
    from django.core.paginator import Page
    pagina = Page(filas, numero, paginador)
    return paginador, pagina, filas, pagina.has_other_pages()
