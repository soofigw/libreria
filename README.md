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

## Práctica 13 · Órdenes, pagos y búsquedas

### Inicio sin credenciales externas

Para un clon nuevo, copia `.env.ejemplo` a `.env` y asigna valores locales a
`DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD`. Deja vacías las variables de Stripe
y OAuth y utiliza el backend de correo de consola. Si ya tienes una instalación,
conserva tu `.env` y volumen actuales. La migración asigna $149.00 MXN a los
libros existentes. Puedes editar ese precio desde el catálogo o el administrador.

```sh
docker compose up -d --build --wait
docker compose exec web python manage.py migrate
docker compose exec web python manage.py crear_grupos
docker compose exec web python manage.py cargar_demo_busqueda
docker compose exec web python manage.py test
```

El comando de búsqueda agrega 16 títulos ficticios y se puede repetir. Para probar
en otro clon con PostgreSQL independiente, fija `PUERTO=8013` en el nuevo
`.env` y agrega `-p libreria-p13-verificacion` después de `docker compose`
en todos los comandos anteriores. El perfil `stripe` es opcional. Las pruebas
verifican la firma con eventos de prueba firmados localmente, sustituyen las llamadas
a Stripe y usan el buzón en memoria.

### Habilitar Stripe en modo de prueba

1. Entra al entorno de pruebas de Stripe y copia la clave secreta de prueba a
   `STRIPE_SECRET_KEY` en tu `.env` con un editor local. Se acepta una clave
   `sk_test_` o una `rk_test_` con permisos adecuados para Checkout y la CLI.
2. En el mismo archivo, añade `web` a la lista de `DJANGO_ALLOWED_HOSTS`,
   conserva los hosts actuales y fija `LIBRERIA_URL=http://localhost:8000`
   (ajústala al host y puerto que usarás en el navegador).
3. Ejecuta el bloque siguiente desde la raíz. Guarda el secreto del listener
   directamente en `.env` sin mostrarlo en la terminal. Si el comando falla,
   revisa la clave en el editor antes de volver a intentar.

```sh
python3 - <<'PY'
from pathlib import Path
import re
import subprocess

ruta = Path(".env")
resultado = subprocess.run(
    ["docker", "compose", "run", "--rm", "--no-deps", "-T", "--entrypoint",
     "/bin/sh", "stripe", "-ec",
     'case "$STRIPE_API_KEY" in sk_test_*|rk_test_*) stripe listen --print-secret ;; *) exit 1 ;; esac'],
    capture_output=True, text=True,
)
secreto = resultado.stdout.strip()
if resultado.returncode or not re.fullmatch(r"whsec_[A-Za-z0-9_]+", secreto):
    raise SystemExit("Stripe CLI no devolvió un secreto válido. Revisa el acceso de prueba.")
contenido = ruta.read_text()
linea = "STRIPE_WEBHOOK_SECRET=" + secreto
if re.search(r"^STRIPE_WEBHOOK_SECRET=.*$", contenido, re.MULTILINE):
    contenido = re.sub(r"^STRIPE_WEBHOOK_SECRET=.*$", linea, contenido, flags=re.MULTILINE)
else:
    contenido = contenido.rstrip("\n") + "\n" + linea + "\n"
ruta.chmod(0o600)
ruta.write_text(contenido)
print("Secreto del listener guardado en .env.")
PY

docker compose --profile stripe up -d --build --wait
docker compose logs stripe
```

Para constatar la entrega real del correo, utiliza una cuenta de la Librería con
un buzón que controles y conserva el SMTP de OCI configurado como se describe en
la sección de correo. Revisa `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`,
`EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_USE_SSL` y
`DEFAULT_FROM_EMAIL` en el editor. Este último debe ser un remitente aprobado
en OCI. Las claves de Stripe y el secreto del listener son independientes.
El listener reenvía al webhook dentro de la red de Compose. Los logs filtran
las líneas que contienen claves de Stripe o el secreto de firma.

### Rutas y evidencias

| Evidencia | Dónde obtenerla |
| --- | --- |
| Checkout con un libro | Inicia sesión en [la Librería](http://localhost:8000/cuentas/login/), abre [el catálogo de demostración](http://localhost:8000/libros/?q=cronicas+de+mexico), entra al detalle y pulsa **Comprar con Stripe (prueba)**. Captura el título, el importe y el indicador de prueba. |
| Éxito y dos órdenes pagadas | Compra dos libros distintos con `4242 4242 4242 4242`, una fecha futura y un CVC ficticio. Tras cada pago, conserva la pantalla de retorno `/libros/compras/<orden>/exito/`. Si aún indica **Pendiente**, recarga tras la llegada del webhook. Captura las dos filas **Pagada** en [Mis compras](http://localhost:8000/libros/mis-compras/). |
| Libro ya comprado | Abre nuevamente uno de los dos detalles `/libros/<libro>/` y captura **Ya lo compraste**. |
| Evento y respuesta | Ejecuta el comando de logs que aparece debajo de la tabla. Captura el evento y el HTTP 200 del mismo identificador. |
| Confirmación OCI | Abre en tu buzón el correo **Librería · Compra confirmada #…**. Captura el título, número de orden e importe. |
| Tarjeta rechazada y estado | En un tercer libro, usa `4000 0000 0000 0002` en Checkout con una fecha futura y un CVC ficticio. Captura el error de Stripe y la orden **Pendiente** en [Mis compras](http://localhost:8000/libros/mis-compras/). |
| Consulta sin acentos | Abre [la búsqueda de cronicas de mexico](http://localhost:8000/libros/?q=cronicas+de+mexico) y captura el título «Crónicas de México». |
| Segunda página | Usa [consulta y máximo de 169 MXN](http://localhost:8000/libros/?q=cronicas+de+mexico&precio_max=169) y pulsa **Siguiente**. Captura la barra del navegador con `q`, `precio_max` y `page=2`. |
| Filtro de precio | Abre [la búsqueda con máximo de 100 MXN](http://localhost:8000/libros/?q=cronicas+de+mexico&precio_max=100) y captura los resultados y el valor del filtro. |
| Pruebas e historial | Ejecuta `docker compose exec web python manage.py test` y `git log --oneline`. |

```sh
docker compose logs --no-color stripe | rg 'checkout\.session\.completed|\[200\]'
```

[Órdenes en el administrador](http://localhost:8000/admin/libros/orden/) muestra
el estado y las referencias de Stripe a cuentas con permisos. El webhook
`POST /libros/stripe/webhook/` recibe los eventos de Stripe CLI. Si sales de Checkout
por el enlace de regreso, la ruta `/libros/compras/<orden>/cancelacion/`
muestra el estado actual de la orden. Guarda tus capturas en `evidencias/`.
Recorta cualquier dato personal y la URL completa de la sesión alojada de Stripe
antes de añadir las imágenes al PDF. La URL de entrega es
[soofigw/libreria](https://github.com/soofigw/libreria).

### Respuestas de los retos

- **Evento repetido.** Se bloquea la fila de la orden durante la confirmación.
  La primera entrega válida guarda el pago y programa un correo para después
  del commit. Las siguientes entregas encuentran la orden pagada y devuelven
  HTTP 200 sin repetir la transición ni programar otro correo. Si SMTP falla,
  la orden conserva su estado pagado y queda un aviso con el número de orden
  en los logs de `web`. El correo no se reintenta automáticamente.
- **Tarjeta rechazada.** Checkout muestra el rechazo y permite reintentar.
  La orden sigue pendiente mientras la sesión está activa y pasa a expirada
  si termina sin pago. Un intento expirado puede abrir una nueva sesión.
- **Paginación.** Los enlaces reutilizan los parámetros GET de la búsqueda y
  cambian `page`. Por ejemplo,
  `/libros/?q=cronicas+de+mexico&precio_max=169&page=2`.
  El orden por título y clave primaria se mantiene entre páginas.
- **Precio.** El servidor lee el precio de `Libro`, lo guarda en la orden
  en MXN y lo convierte a centavos para crear Checkout. El webhook compara
  importe, moneda, sesión, referencia de orden e intento.
- **Firma.** Stripe firma el cuerpo original junto con una marca temporal.
  La verificación comprueba el origen y la integridad del evento. Una firma
  inválida recibe HTTP 400, y la página de retorno solo consulta la orden.

Referencias oficiales: [Pruebas de Stripe](https://docs.stripe.com/testing),
[confirmación de Checkout](https://docs.stripe.com/checkout/fulfillment) y
[búsqueda PostgreSQL de Django](https://docs.djangoproject.com/en/5.2/ref/contrib/postgres/lookups/).
