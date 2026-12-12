from django.urls import path

from . import views

app_name = "libros"
urlpatterns = [
    path("", views.ListaLibros.as_view(), name="lista"),
    path("agregar/", views.CrearLibro.as_view(), name="agregar"),
    path("<int:pk>/", views.DetalleLibro.as_view(), name="detalle"),
    path("<int:pk>/editar/", views.EditarLibro.as_view(), name="editar"),
    path("<int:pk>/eliminar/", views.EliminarLibro.as_view(), name="eliminar"),
    path("<int:libro_pk>/resenas/publicar/", views.CrearResena.as_view(), name="publicar_resena"),
    path("resenas/<int:pk>/editar/", views.EditarResena.as_view(), name="editar_resena"),
    path("resenas/<int:pk>/eliminar/", views.EliminarResena.as_view(), name="eliminar_resena"),
]
