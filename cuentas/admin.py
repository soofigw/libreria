from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import UsuarioCambioForm, UsuarioCreacionForm
from .models import UsuarioPersonalizado


@admin.register(UsuarioPersonalizado)
class UsuarioPersonalizadoAdmin(UserAdmin):
    add_form = UsuarioCreacionForm
    form = UsuarioCambioForm
    fieldsets = UserAdmin.fieldsets
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "email", "password1", "password2")}),
    )


admin.site.site_header = "Administración de Librería"
admin.site.site_title = "Librería"
admin.site.index_title = "Panel de administración"
