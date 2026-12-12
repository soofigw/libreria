from django.contrib import admin
from django.utils.html import format_html

from .models import Libro, Resena


class ResenaInline(admin.TabularInline):
    model = Resena
    extra = 0


@admin.register(Libro)
class LibroAdmin(admin.ModelAdmin):
    list_display = ("miniatura", "titulo", "autor")
    readonly_fields = ("miniatura",)
    search_fields = ("titulo", "autor")
    inlines = (ResenaInline,)

    @admin.display(description="Portada")
    def miniatura(self, libro):
        return format_html('<img src="{}" width="56" alt="">', libro.portada_url)
