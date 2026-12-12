from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError


def validar_portada(archivo):
    if archivo.size > 5 * 1024 * 1024:
        raise ValidationError("La portada debe pesar como máximo 5 MiB.")
    try:
        with Image.open(archivo) as imagen:
            formatos = {"JPEG": {".jpg", ".jpeg"}, "PNG": {".png"}, "WEBP": {".webp"}}
            extension = archivo.name.lower().rsplit(".", 1)[-1]
            if f".{extension}" not in formatos.get(imagen.format, set()):
                raise ValidationError("Elige una portada JPEG, PNG o WebP con la extensión correspondiente.")
            if max(imagen.size) > 4096:
                raise ValidationError("La portada admite hasta 4096 píxeles por lado.")
            imagen.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as error:
        raise ValidationError("La portada no es una imagen válida.") from error
    finally:
        archivo.seek(0)
