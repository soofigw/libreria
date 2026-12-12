from django.urls import path

from .views import AcercaDeView, InicioView

urlpatterns = [
    path("", InicioView.as_view(), name="inicio"),
    path("acerca-de/", AcercaDeView.as_view(), name="acerca_de"),
]
