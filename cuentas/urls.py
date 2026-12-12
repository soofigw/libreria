from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from .views import RegistroView

urlpatterns = [
    path("ingresar/", LoginView.as_view(), name="login"),
    path("salir/", LogoutView.as_view(), name="logout"),
    path("registro/", RegistroView.as_view(), name="registro"),
]
