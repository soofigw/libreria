from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Configura los grupos Catálogo y Moderadores."

    @transaction.atomic
    def handle(self, *args, **options):
        roles = {
            "Catálogo": ("add_libro", "change_libro", "delete_libro"),
            "Moderadores": ("delete_resena",),
        }
        for nombre, codigos in roles.items():
            permisos = list(Permission.objects.filter(
                content_type__app_label="libros", codename__in=codigos,
            ).order_by("codename"))
            if len(permisos) != len(codigos):
                raise CommandError("Aplica las migraciones antes de crear los grupos.")
            grupo, creado = Group.objects.get_or_create(name=nombre)
            grupo.permissions.add(*permisos)
            estado = "creado" if creado else "verificado"
            self.stdout.write(f"{nombre}: {estado} ({', '.join(p.codename for p in permisos)})")
