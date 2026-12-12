from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import UsuarioPersonalizado


class UsuarioCreacionForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = UsuarioPersonalizado
        fields = ("username", "email", "fecha_nacimiento")


class UsuarioCambioForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = UsuarioPersonalizado
