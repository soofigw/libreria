from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin, UserPassesTestMixin
from django.db import IntegrityError, transaction
from django.db.models import Avg, Prefetch, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from .catalogo import pagina_catalogo
from .forms import BusquedaLibros
from .models import Libro, Orden, Resena


class ListaLibros(ListView):
    model = Libro
    context_object_name = "libros"
    paginate_by = 12

    def get_queryset(self):
        self.busqueda = BusquedaLibros(self.request.GET)
        libros = super().get_queryset()
        if not self.busqueda.is_valid():
            return libros.none()
        consulta = self.busqueda.cleaned_data["q"]
        precio_max = self.busqueda.cleaned_data["precio_max"]
        if consulta:
            libros = libros.filter(
                Q(titulo__unaccent__icontains=consulta) | Q(autor__unaccent__icontains=consulta)
            )
        if precio_max is not None:
            libros = libros.filter(precio__lte=precio_max)
        return libros.annotate(promedio=Avg("resenas__puntuacion")).order_by("titulo", "pk")



    def paginate_queryset(self, queryset, page_size):
        if self.busqueda.errors:
            return super().paginate_queryset(queryset, page_size)
        return pagina_catalogo(self, queryset, page_size, super().paginate_queryset)

    def get_context_data(self, **kwargs):
        return super().get_context_data(busqueda=self.busqueda, **kwargs)


class DetalleLibro(DetailView):
    model = Libro

    def get_queryset(self):
        return Libro.objects.prefetch_related(
            Prefetch("resenas", queryset=Resena.objects.select_related("autor"))
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        resenas = list(self.object.resenas.all())
        context["resenas"] = resenas
        context["puede_publicar"] = self.request.user.is_authenticated and not any(
            resena.autor_id == self.request.user.pk for resena in resenas
        )
        context["ya_comprado"] = self.request.user.is_authenticated and Orden.objects.filter(
            libro=self.object, usuario=self.request.user, estado=Orden.Estado.PAGADA,
        ).exists()
        return context


class FormularioLibro(LoginRequiredMixin, PermissionRequiredMixin):
    model = Libro
    fields = ("titulo", "autor", "descripcion", "precio", "portada")
    template_name = "libros/formulario.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        if "data" in kwargs and "precio" not in kwargs["data"]:
            datos = kwargs["data"].copy()
            datos["precio"] = self.object.precio if self.object else Libro._meta.get_field("precio").get_default()
            kwargs["data"] = datos
        return kwargs


class CrearLibro(FormularioLibro, CreateView):
    permission_required = "libros.add_libro"
    extra_context = {"encabezado": "Agregar libro"}


class EditarLibro(FormularioLibro, UpdateView):
    permission_required = "libros.change_libro"
    extra_context = {"encabezado": "Editar libro"}


class EliminarLibro(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Libro
    permission_required = "libros.delete_libro"
    template_name = "libros/confirmar_eliminacion.html"
    success_url = reverse_lazy("libros:lista")
    http_method_names = ["get", "head", "post", "options"]
    extra_context = {"encabezado": "Eliminar libro"}

    def get_context_data(self, **kwargs):
        return super().get_context_data(cancelar_url=self.object.get_absolute_url(), **kwargs)


class CrearResena(LoginRequiredMixin, CreateView):
    model = Resena
    fields = ("texto", "puntuacion")
    template_name = "libros/formulario.html"
    extra_context = {"encabezado": "Publicar reseña"}

    def get_libro(self):
        return get_object_or_404(Libro, pk=self.kwargs["libro_pk"])

    def get_context_data(self, **kwargs):
        return super().get_context_data(libro=self.get_libro(), **kwargs)

    def form_valid(self, form):
        libro = self.get_libro()
        form.instance.libro = libro
        form.instance.autor = self.request.user
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            if not libro.resenas.filter(autor=self.request.user).exists():
                raise
            form.add_error(None, "Ya publicaste una reseña para este libro.")
            return self.form_invalid(form)
        return redirect(libro)


class ResenaPropia(LoginRequiredMixin, UserPassesTestMixin):
    model = Resena

    def get_queryset(self):
        return Resena.objects.select_related("libro")

    def test_func(self):
        return self.get_object().autor_id == self.request.user.pk

    def get_success_url(self):
        return self.object.libro.get_absolute_url()

    def get_context_data(self, **kwargs):
        return super().get_context_data(libro=self.object.libro, **kwargs)


class EditarResena(ResenaPropia, UpdateView):
    fields = ("texto", "puntuacion")
    template_name = "libros/formulario.html"
    extra_context = {"encabezado": "Editar reseña"}


class EliminarResena(ResenaPropia, DeleteView):
    template_name = "libros/confirmar_eliminacion.html"
    http_method_names = ["get", "head", "post", "options"]
    extra_context = {"encabezado": "Eliminar reseña"}

    def test_func(self):
        return self.request.user.has_perm("libros.delete_resena") or super().test_func()

    def get_context_data(self, **kwargs):
        return super().get_context_data(cancelar_url=self.get_success_url(), **kwargs)
