from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("", include("paginas.urls")),
    path("cuentas/", include("allauth.urls")),
    path("admin/", admin.site.urls),
]
