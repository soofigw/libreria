# Librería · Práctica 11

Proyecto de Frameworks de Software II. Usa Python 3.13, Django 5.2 LTS, PostgreSQL 18, django-allauth, environs, Bootstrap 5.3 y crispy forms. Los tags `practica-10` y `unidad-3-final` identifican versiones previas.

## Arranque local

```sh
git clone https://github.com/soofigw/libreria.git
cd libreria
cp .env.ejemplo .env
chmod 600 .env
```

Con Docker Desktop abierto, edita el archivo privado `.env`. Cambia `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD` por valores locales nuevos al inicializar una base. Para una base existente conserva sus credenciales. `DJANGO_DEBUG` y `DJANGO_ALLOWED_HOSTS` controlan el entorno local. `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` y `POSTGRES_PORT` configuran la conexión a PostgreSQL. La base permanece en la red privada de Compose.

```sh
docker compose up -d --build --wait
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

Abre [Librería](http://localhost:8000/) o el [administrador](http://localhost:8000/admin/). Usa `localhost` para todo el flujo, incluidos los enlaces de correo y OAuth. `PUERTO` controla el puerto publicado en la Mac. Después de cambiarlo recrea `web` con `docker compose up -d web` y actualiza ambas URLs de callback. El puerto interno de Django sigue siendo 8000.

El registro público pide correo y contraseña, con fecha de nacimiento opcional. El administrador conserva el formulario del usuario personalizado y el acceso administrativo por nombre de usuario. Las cuentas públicas existentes deben verificar su dirección la primera vez que entren. El backend de consola de desarrollo escribe los enlaces en los logs del servicio. Trata esos enlaces como credenciales temporales.

## Google y GitHub

| Proveedor | Callback exacto con `PUERTO=8000` | Variables en `.env` |
| --- | --- | --- |
| Google | `http://localhost:8000/cuentas/google/login/callback/` | `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` |
| GitHub | `http://localhost:8000/cuentas/github/login/callback/` | `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` |

1. En [Google Auth Platform](https://console.cloud.google.com/auth/overview), crea o selecciona un proyecto. Configura **Branding** y **Audience**. Si la aplicación externa está en modo de pruebas, añade la cuenta que entrará como usuaria de prueba. En **Clients**, crea un cliente de tipo **Web application** y registra el callback de Google como URI de redirección autorizada. Guarda los dos valores directamente en `.env`. [Guía de Google](https://developers.google.com/identity/protocols/oauth2/web-server).
2. En [GitHub Developer Settings](https://github.com/settings/developers), abre **OAuth Apps → New OAuth App**. Escribe **Librería** como nombre y `http://localhost:8000/` como Homepage URL. Registra el callback de GitHub en Authorization callback URL. Genera un client secret y guarda ambos valores directamente en `.env`. [Guía de GitHub](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/creating-an-oauth-app).
3. Ejecuta `docker compose up -d --force-recreate web`. Abre [el ingreso](http://localhost:8000/cuentas/login/) y autoriza cada proveedor. Para asociar un proveedor a un usuario existente, primero entra con el correo verificado de ese usuario y abre **Cuentas conectadas**. Si pruebas altas independientes, usa cuentas de proveedor con correos diferentes.
4. Verifica la sesión y el registro correspondiente en [Social accounts](http://localhost:8000/admin/socialaccount/socialaccount/). Anota los nombres de campos de **Extra data** observados y oculta valores personales en las evidencias. La configuración solicita identificación y correo y desactiva el almacenamiento de tokens. Las aplicaciones se configuran en `.env`. Evita crear registros **Social applications** en el administrador para los mismos proveedores.

## Envío real con OCI Email Delivery

1. En la consola de OCI, selecciona la región donde usarás **Email Delivery**. Abre **SMTP Connection** en esa región y copia el hostname mostrado. El endpoint depende de la región del servicio de correo.
2. Configura un dominio de envío dedicado, por ejemplo un subdominio de la práctica, y revisa sus registros DNS actuales antes de editar. Publica el registro DKIM y el mecanismo SPF indicados por OCI para ese dominio y región. Conserva los mecanismos de los remitentes existentes si comparten el mismo nombre DNS y reúne los mecanismos en un único registro SPF por nombre. Verifica DKIM y crea un **Approved Sender** en la misma región. [Configuración de Email Delivery](https://docs.oracle.com/en-us/iaas/Content/Email/Reference/gettingstarted.htm).
3. En el usuario de OCI autorizado para el envío, genera credenciales SMTP y guarda ambos valores directamente en `.env`. Configura `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`, `EMAIL_HOST` con el endpoint de la consola, `EMAIL_PORT=587`, `EMAIL_USE_TLS=True`, `EMAIL_USE_SSL=False` y `DEFAULT_FROM_EMAIL` con la dirección exacta del remitente aprobado. `EMAIL_HOST_USER` y `EMAIL_HOST_PASSWORD` corresponden a las credenciales SMTP. [Conexión SMTP de OCI](https://docs.oracle.com/en-us/iaas/Content/Email/Tasks/configuresmtpconnection.htm).
4. Recrea `web`. Desde [Librería](http://localhost:8000/) registra un correo personal que puedas consultar en la Mac. Abre el correo allí, verifica los resultados SPF y DKIM en los encabezados originales, confirma la cuenta e inicia sesión. Luego solicita la recuperación, verifica **Revisa tu correo**, abre el correo de restablecimiento y entra con la contraseña nueva. Guarda evidencias con enlaces activos, códigos y datos personales ocultos.

## Pruebas y clon independiente

```sh
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test
docker compose exec web python manage.py test -v 2
```

La suite usa PostgreSQL y un buzón en memoria. Verifica registro, confirmación, acceso, cierre, cambio y recuperación de contraseña. El ingreso real con proveedores y la entrega a un buzón personal requieren credenciales externas y comprobación manual.

Desde otro clon, prepara un `.env` nuevo con `PUERTO=8001`, secretos locales nuevos, los campos OAuth vacíos y el backend de consola. Usa un nombre Compose distinto y ejecuta las migraciones y la suite.

```sh
docker compose -p libreria-p11-verificacion up -d --build --wait
docker compose -p libreria-p11-verificacion exec web python manage.py migrate
docker compose -p libreria-p11-verificacion exec web python manage.py test
```

`.env`, `.env.admin-local` y las evidencias locales se excluyen de Git y del contexto de construcción. `.env.ejemplo` contiene valores de ejemplo.

## Práctica 12 · Libros, reseñas y permisos

### Instalación local

Si ya tienes la Librería configurada, usa su `.env` y su volumen de PostgreSQL actuales. Para una instalación nueva, ejecuta `cp .env.ejemplo .env` y asigna valores locales a `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`. Mantén `DJANGO_DEBUG=True` para servir portadas y generar datos ficticios. Puedes cambiar `PUERTO` si el puerto 8000 está ocupado. Los valores de OAuth y del correo se configuran según las secciones anteriores.

```sh
docker compose up -d --build --wait
docker compose exec web python manage.py migrate
docker compose exec web python manage.py crear_grupos
docker compose exec web python manage.py test
```

Abre [Libros](http://localhost:8000/libros/). El catálogo y el detalle son públicos. Las cuentas autenticadas pueden publicar una reseña por libro y editar o eliminar su propia reseña. Desde [Usuarios](http://localhost:8000/admin/cuentas/usuariopersonalizado/), una cuenta administradora puede asignar estos grupos:

| Grupo | Permisos en el catálogo |
| --- | --- |
| Catálogo | Agregar, editar y eliminar libros |
| Moderadores | Eliminar reseñas ajenas |

Ejecuta `crear_grupos` después de migrar. Se puede volver a ejecutar. Conserva los miembros de cada grupo y añade los permisos requeridos que falten.

### Catálogo ficticio de demostración

```sh
mkdir -p evidencias
(umask 077; docker compose exec -T web python manage.py cargar_demo_libros > evidencias/credenciales-demo-local.txt)
```

El comando genera seis libros ficticios, cinco portadas originales, seis reseñas y cuatro cuentas con direcciones `p12_demo_autor@example.test`, `p12_demo_lector@example.test`, `p12_demo_catalogo@example.test` y `p12_demo_moderador@example.test`. Las contraseñas aleatorias se muestran al crear cada cuenta. Conserva el archivo local y usa otro nombre de salida si repites el comando. Puedes volver a cargar el catálogo para reconstruir portadas de demostración faltantes.

### Portadas

Los formularios aceptan JPEG, PNG y WebP con su extensión correspondiente, hasta 5 MiB y 4096 píxeles por lado. Los libros sin portada usan una imagen genérica estática. El administrador muestra una miniatura en el listado y en el formulario. Los archivos subidos se guardan en `media/portadas/` dentro del directorio montado en `/app`. Así sobreviven a la recreación de `web`. Git y Docker excluyen `media/`. Con `DJANGO_DEBUG=False`, configura el servidor de archivos para que sirva `/media/` desde `MEDIA_ROOT`.

### Validación con otro proyecto Compose

Desde una copia limpia, crea un `.env` desde `.env.ejemplo` con otro puerto, por ejemplo `8012`, valores locales y OAuth vacío. Usa un nombre Compose distinto para que PostgreSQL tenga su propio volumen.

```sh
docker compose -p libreria-p12-verificacion up -d --build --wait
docker compose -p libreria-p12-verificacion exec web python manage.py migrate
docker compose -p libreria-p12-verificacion exec web python manage.py crear_grupos
docker compose -p libreria-p12-verificacion exec web python manage.py test
```
