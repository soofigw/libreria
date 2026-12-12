from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import UsuarioPersonalizado


class UsuarioCreacionForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = UsuarioPersonalizado
        fields = ("username", "email", "fecha_nacimiento")


class UsuarioCambioForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = UsuarioPersonalizado


class RegistroLibreriaForm(forms.Form):
    fecha_nacimiento = forms.DateField(
        label="Fecha de nacimiento",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def signup(self, request, user):
        user.fecha_nacimiento = self.cleaned_data["fecha_nacimiento"]
        user.save(update_fields=["fecha_nacimiento"])
