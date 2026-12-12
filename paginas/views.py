from django.views.generic import TemplateView


class InicioView(TemplateView):
    template_name = "paginas/inicio.html"


class AcercaDeView(TemplateView):
    template_name = "paginas/acerca_de.html"
