from django.urls import path

from . import pagos, views

app_name = "libros"
urlpatterns = [
    path("mis-compras/", pagos.mis_compras, name="mis_compras"),
    path("<int:pk>/comprar/", pagos.comprar, name="comprar"),
    path("compras/<int:pk>/exito/", pagos.resultado_compra, name="compra_exitosa"),
    path("compras/<int:pk>/cancelacion/", pagos.resultado_compra, {"cancelada": True}, name="compra_cancelada"),
    path("stripe/webhook/", pagos.webhook_stripe, name="webhook_stripe"),
    path("", views.ListaLibros.as_view(), name="lista"),
    path("agregar/", views.CrearLibro.as_view(), name="agregar"),
    path("<int:pk>/", views.DetalleLibro.as_view(), name="detalle"),
    path("<int:pk>/editar/", views.EditarLibro.as_view(), name="editar"),
    path("<int:pk>/eliminar/", views.EliminarLibro.as_view(), name="eliminar"),
    path("<int:libro_pk>/resenas/publicar/", views.CrearResena.as_view(), name="publicar_resena"),
    path("resenas/<int:pk>/editar/", views.EditarResena.as_view(), name="editar_resena"),
    path("resenas/<int:pk>/eliminar/", views.EliminarResena.as_view(), name="eliminar_resena"),
]
