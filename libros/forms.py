from django import forms


class BusquedaLibros(forms.Form):
    q = forms.CharField(label="Título o autor", required=False, max_length=200)
    precio_max = forms.DecimalField(
        label="Precio máximo (MXN)", required=False,
        min_value=0, max_digits=7, decimal_places=2,
    )

    q.widget.attrs["class"] = "form-control"
    precio_max.widget.attrs["class"] = "form-control"
