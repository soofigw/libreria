from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import UsuarioCreacionForm


class RegistroView(CreateView):
    form_class = UsuarioCreacionForm
    template_name = "registration/registro.html"
    success_url = reverse_lazy("login")
