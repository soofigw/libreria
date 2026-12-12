from django.contrib import admin
from django.utils.html import format_html

from .models import Libro, Orden, Resena


class ResenaInline(admin.TabularInline):
    model = Resena
    extra = 0


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ("miniatura", "titulo", "autor", "precio")
    readonly_fields = ("miniatura",)
    search_fields = ("titulo", "autor")
    inlines = (ResenaInline,)

    @admin.display(description="Portada")
    def miniatura(self, libro):
        return format_html('<img src="{}" width="56" alt="">', libro.portada_url)


@admin.register(Orden)
class OrdenAdmin(admin.ModelAdmin):
    list_display = ("id", "titulo_libro", "usuario", "importe", "moneda", "estado", "creada")
    list_filter = ("estado",)
    search_fields = ("titulo_libro", "stripe_sesion_id", "stripe_pago_id")
    readonly_fields = (
        "usuario", "libro", "titulo_libro", "importe", "moneda", "estado", "creada",
        "pagada", "intento", "inicio_intento", "stripe_sesion_id", "stripe_pago_id",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
