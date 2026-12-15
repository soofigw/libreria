# Librería en producción

Para la entrega final consulta [Rendimiento y validación](#rendimiento-y-validación), [Despliegue en Rocky Linux](#despliegue-en-rocky-linux) y [Evidencias](#evidencias). Los apartados previos conservan las instrucciones de desarrollo.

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

## Rendimiento y validación

El entorno de desarrollo se inicia con el procedimiento de arriba. Si ya existe una instalación, conserva su .env y ejecuta `docker compose up -d --build --wait web` y `docker compose exec web python manage.py migrate`. El primer comando incorpora Redis, Pillow 13 y las dependencias nuevas. La migración 0004 conserva las reseñas sin inventar calificaciones. Deja DJANGO_TOOLBAR=False normalmente. El administrador local sigue en /admin/ por defecto.

### Reproducción desde cero

Usa un directorio y proyecto nuevos. Antes de publicar los commits, clona la carpeta local desde su directorio padre. Después de publicarlos puedes sustituir ./libreria por la URL del repositorio. Elige un puerto libre y credenciales locales nuevas en .env.

```sh
git clone --no-local ./libreria libreria-final-limpia
cd libreria-final-limpia
cp .env.ejemplo .env
# Ajusta PUERTO y LIBRERIA_URL al mismo puerto. Usa 8154 solo si está libre.
dc() { docker compose -p libreria-final14 "$@"; }
dc up -d --build --wait
dc exec web python manage.py migrate
dc exec web python manage.py crear_grupos
dc exec web python manage.py cargar_catalogo
dc exec web python manage.py makemigrations --check --dry-run
dc exec web python manage.py test
dc ps
git status -sb
```

Validación local del código 84d4156 con volúmenes nuevos, puerto 8154, cinco portadas, cero migraciones pendientes de generar y 75 pruebas aprobadas. No se copiaron credenciales de integraciones. Cambia también el nombre de proyecto al repetir. El clon comprueba el procedimiento aquí descrito. Falta contrastarlo con cualquier anexo docente independiente.

### Medición de SQL

En dos clones aislados usa ae95ed5 para la línea base y el código final para la segunda medición. Activa DJANGO_DEBUG=True y DJANGO_TOOLBAR=True solo en la Mac, con el puerto en loopback. Usa proyectos y puertos distintos. Arranca y migra sin cargar el catálogo. En cada base vacía ejecuta lo siguiente una vez.

```sh
dc exec -T web python manage.py shell <<'PY'
from django.contrib.auth import get_user_model
from libros.models import Libro, Resena
libros = [Libro.objects.create(titulo=f"Relatos {i:02}", autor="Editorial del Norte",
          descripcion="Historias breves de Monterrey.") for i in range(1, 17)]
for i in range(5):
    autor = get_user_model().objects.create(username=f"lector{i}")
    Resena.objects.create(libro=libros[0], autor=autor, texto="Una lectura interesante.")
PY
```

Abre sin sesión /libros/1/ y /libros/. Captura la barra SQL en la primera visita y al recargar. La comparación local usó la misma base sintética antes y después de migrar, sin puntuaciones en las capturas finales.

| Vista | Antes | Después en frío | Al repetir |
|---|---:|---:|---:|
| Detalle | 3 | 2 | 2 |
| Lista | 2 | 2 | 0 |

El detalle precarga reseñas con Prefetch y une autores con select_related. La lista calcula Avg mediante annotate, conserva el orden por título e id y muestra la media y estrellas redondeadas de 1 a 5. Los índices cubren precio y orden. No se ha medido ganancia individual de cada índice. Los tiempos de una captura aislada no permiten inferir latencia en producción.

Redis guarda durante 300 segundos las filas y el total por filtros y página. La plantilla y permisos se evalúan por petición. Guardar o eliminar un libro o reseña invalida la versión de inmediato y al confirmar la transacción, incluidos formularios administrativos y cascadas. Evita update, bulk_create, bulk_update y SQL directo sin invalidar porque omiten señales de guardado. Tras una importación externa ejecuta tras confirmar los cambios `dc exec web python manage.py shell -c 'from libros.catalogo import invalidar_catalogo; invalidar_catalogo()'`. Las pruebas unitarias usan caché en memoria aislada con assertNumQueries. El ensayo adicional contra Redis real dio 2 y 0 consultas y volvió a 2 tras cada escritura.

### Seguridad y revisión pendiente con compañero

El primer pip-audit detectó 42 avisos en Pillow 12.3.0. Tras subir a 13, la auditoría del entorno instalado no encontró avisos conocidos. Repite después de reconstruir, sin instalar el auditor en la aplicación permanente.

```sh
mkdir -p evidencias
dc run --rm --no-deps -T web sh -ec 'pip freeze > /tmp/instalado; pip install -q pip-audit; pip-audit --no-deps --disable-pip -r /tmp/instalado' > evidencias/auditoria.txt 2>&1
```

Usa dos usuarios de prueba y registra para cada caso fecha, versión, resultado esperado, resultado observado y corrección. Ninguna casilla representa una revisión ya realizada.

- [ ] Probar registro, verificación, OAuth y cierre. Un visitante no puede comprar ni publicar. Un lector no puede modificar libros. Catálogo solo gestiona libros. Moderadores pueden borrar reseñas ajenas y no editarlas.
- [ ] Cambiar de sesión y comprobar aislamiento de reseñas, órdenes, resultados y botones aun tras calentar la caché. Probar eliminación administrativa y edición de una reseña integrada.
- [ ] Comprobar rechazo sin CSRF, escape de HTML en reseñas, portadas inválidas o mayores a 5 MiB y ausencia de acceso a .env, código y respaldos. Solo las portadas son públicas.
- [ ] Confirmar precio y moneda del servidor, firma de Stripe, sesión, intento, importe, pago y referencia. Repetir la entrega no debe duplicar el correo. Se corrigió el error 500 ante un evento incompleto sin objeto, ahora cubierto por test_evento_incompleto.
- [ ] Revisar 400, 403, 404 y 500 con DEBUG desactivado, ruta administrativa y alertas. SeguridadTests valida errores, archivos, XSS y correo en memoria. No publicar trazas, cookies ni enlaces de verificación.
- [ ] Registrar dictamen del compañero y repetir las pruebas fallidas después de corregirlas.

## Despliegue en Rocky Linux

**Despliegue remoto pendiente de autorización.** La instancia inspeccionada usa x86_64. La compilación de Dockerfile.prod se realiza para linux/amd64. Se conserva HSTS durante una hora sin preload. No hay comprobaciones silenciadas.

### Perfil para 764 MiB

| Servicio | Memoria máxima | CPU máxima | Ajustes |
|---|---:|---:|---|
| Web | 144 MiB | 0.75 | Gunicorn 27.0.1, 1 trabajador gthread, 2 hilos, 60 s, sin socket de control |
| PostgreSQL 18 | 88 MiB | 0.50 | 12 conexiones, shared_buffers 12 MB, work_mem 1 MB por operación, maintenance_work_mem 8 MB |
| Redis 8 | 40 MiB | 0.15 | maxmemory 6 MB, allkeys-lru, sin RDB ni AOF |
| Total | 272 MiB | 1.40 | Máximos de contenedores, sin reserva de RAM |

El límite combinado de memoria y swap de cada servicio iguala el límite de memoria. Verifica que el motor lo aplique. El presupuesto excluye procesos del host y trabajos adicionales. PostgreSQL conserva la durabilidad de sus escrituras, usa un proceso de autovacuum, sin JIT ni paralelismo por consulta. effective_cache_size de 48 MB es una estimación para el planificador. Redis descarta entradas bajo presión y Django las reconstruye. La memoria del proceso incluye módulos y otros gastos además de las claves.

**Puerta de entrada propuesta.** Antes de proceder observar al menos diez minutos de carga representativa con free -m, vmstat 1 y sudo docker stats. Exigir como mínimo 422 MiB de MemAvailable antes de añadir los tres servicios para dejar 150 MiB incluso si alcanzan sus límites. Es un margen operativo propuesto, no una garantía. Las dos muestras anteriores de 399 y 418 MiB quedan por debajo. Si persiste, ampliar capacidad o aislar la carga. Conservar los límites de los otros proyectos.

**Interrupción.** No abrir tráfico ante reinicios, OOM, servicios no saludables, 5xx inesperados o deterioro de un sitio vecino. Suspender la prueba si MemAvailable baja de 150 MiB durante 30 s o vmstat muestra salida continua a swap durante 30 s. Registrar memory.events, estado y latencia de cada sitio. El contador max puede aumentar por recuperación de caché de archivos sin que ocurra OOM. Si hay degradación, detener únicamente el nuevo proyecto con prod stop web db redis, conservar los datos y revisar antes de reintentar. Si ya hay tráfico, activar mantenimiento del sitio antes de retirarlo y revertir solo sus cambios de DNS y Nginx con autorización.

Ejecuta migraciones, check y demás tareas de Django antes de iniciar Gunicorn, una por una. Lanzar otro intérprete dentro del contenedor web activo puede superar 144 MiB. Una tarea adicional con compose run mientras web está en ejecución también excede el presupuesto calculado. Para actualizaciones, programa una ventana exclusiva de Librería y respalda antes de cambiar el esquema. No ejecutes la batería de pruebas ni generes carga en el servidor compartido.

### Ensayo local del perfil

Se probó el código e791c7e con las tres imágenes linux/amd64 en Docker Desktop sobre Mac ARM. Se usaron un proyecto y volumen nuevos, cinco libros ilustrados, credenciales ficticias y loopback 8163 para no interferir con otras pruebas. El destino Rocky sigue en 127.0.0.1:8148. El perfil intermedio de 24 MiB para Redis se descartó tras un reinicio y un HTTP 500.

| Fase | Web o tarea Django | PostgreSQL | Redis | Suma de máximos MiB |
|---|---:|---:|---:|---:|
| Inicialización, migración, grupos, catálogo y check | 81.84 | 88.00 | 23.79 | 193.63 |
| Reposo | 114.68 | 71.55 | 24.25 | 210.49 |
| Seis clientes simultáneos | 118.50 | 87.73 | 31.36 | 237.59 |
| Respaldo con verificación | 123.89 | 78.19 | 27.55 | 229.63 |

Se usó memory.peak de cgroup v2 hasta terminar la inicialización. En las demás fases se muestreó memory.current con pausas de 0.2 s, incluyendo caché de archivos y observadores. Los máximos individuales pueden ocurrir en instantes diferentes y el muestreo puede omitir picos breves. Reposo medio agregado de 194.08 MiB. PostgreSQL llegó al límite y registró eventos max. Ningún servicio registró oom_kill en el ensayo final. No extrapolar a cargas de producción ni comparar directamente con docker stats, que descuenta caché.

Para repetir en una instalación local aislada usa el Compose de producción, primero db y redis saludables, después las tareas individuales del procedimiento siguiente. Antes de iniciar Gunicorn, prueba la imagen con `prod run --rm --no-deps -e DJANGO_PRODUCTION=False -e DJANGO_ADMIN_PATH=admin web python manage.py test` solo en la base local de ensayo. Pasaron 75 pruebas. Con producción activa check --deploy emitió solo W021. Arranca web y comprueba los límites con docker inspect. Observa desde cada servicio /sys/fs/cgroup/memory.current, memory.peak y memory.events antes y después de cada fase.

Tras calentar /libros/, observar cinco segundos de reposo. Enviar seis clientes concurrentes con 600 GET en total alternando catálogo, detalles 1 y 2, búsqueda Atlas, filtro precio_max=500 y /static/css/base.css. Usar el Host definitivo y X-Forwarded-Proto https únicamente en el ensayo de loopback. Se obtuvieron 600 respuestas 200, p95 de 688 ms y máximo de 1195 ms. En fase separada ejecutar el respaldo y validar SHA256SUMS. La base y los medios sintéticos ocuparon unos 63 y 66 kB comprimidos. La rama con sudo se probó con comandos simulados. El volumen real de datos, la entrega SMTP, las compras y la carga sostenida en Rocky requieren validación independiente.

### Inventario previo y aislamiento

1. Con autorización, conecta por SSH con el alias privado de Rocky. Consulta `uname -m`, `sudo docker info --format '{{.Architecture}}'`, `sudo docker compose ls`, `sudo docker ps`, `sudo docker volume ls`, `sudo ss -ltnp`, `getenforce` y `sudo nginx -T`. No publiques esta salida. Confirma que libreria-prod, /srv/libreria, 8148 y el archivo libreria.conf están libres. Si hay conflicto, asigna recursos propios y actualiza también proxy_pass. No alteres SplitHome, sus redes ni el servidor predeterminado.
2. Tras validar los servicios y el bloque HTTP nuevo, crea el registro A de libreria.22130870.fs2.jcarlos19.com hacia la IP pública de la instancia. Publica AAAA solo si funciona IPv6. Verifica con dig desde fuera. Revisa reglas OCI y firewalld para HTTP y HTTPS. Mantén SSH limitado a tu acceso y privados 8148, 5432 y 6379.
3. Comprueba que Docker Engine, Compose v2, Nginx, Certbot y su complemento Nginx están disponibles. En Rocky con los repositorios apropiados habilitados, instala solo paquetes faltantes. Si ya hay un motor Docker activo, consérvalo. No ejecutes podas ni reinicios generales.
4. Tras confirmar la arquitectura, construye desde el repositorio en la Mac. Para aarch64 usa linux/arm64 y para x86_64 usa linux/amd64. Detente si no coincide con el motor. Sustituye el alias rocky-libreria por el tuyo. Transfiere solo la imagen y archivos necesarios a una carpeta privada nueva.

```sh
PLATAFORMA=linux/amd64  # Rocky inspeccionado el 15 de diciembre de 2026
docker buildx build --platform "$PLATAFORMA" --load -f Dockerfile.prod -t libreria:final .
docker image inspect libreria:final --format '{{.Os}}/{{.Architecture}}'
docker save libreria:final | gzip > /tmp/libreria-final.tar.gz
ssh rocky-libreria 'mkdir -m 700 ~/libreria-prod'
scp -r /tmp/libreria-final.tar.gz compose.prod.yaml libreria.conf despliegue .env.ejemplo rocky-libreria:~/libreria-prod/
```

### Configuración en el servidor

En ~/libreria-prod carga la imagen con `sudo docker load -i libreria-final.tar.gz`. Comprueba su arquitectura. Crea .env.prod mediante `(umask 077; cp .env.ejemplo .env.prod)` y aplica `chmod 600 .env.prod`. Edita en privado. No imprimas docker compose config con valores interpolados.

| Variable | Valor o procedimiento |
|---|---|
| PUERTO | 8148 o puerto privado verificado |
| DJANGO_ALLOWED_HOSTS | libreria.22130870.fs2.jcarlos19.com |
| LIBRERIA_URL | https://libreria.22130870.fs2.jcarlos19.com |
| DJANGO_DEBUG y DJANGO_TOOLBAR | False |
| DJANGO_SECRET_KEY y POSTGRES_PASSWORD | Genera dos valores independientes con openssl rand -hex 48 |
| DJANGO_ADMIN_PATH | Segmento privado distinto de admin, letras, números y guiones |
| POSTGRES_DB y POSTGRES_USER | Valores propios de esta base, iguales en web y db |
| ERROR_EMAILS | Destinatarios privados separados por comas |
| EMAIL_BACKEND | django.core.mail.backends.smtp.EmailBackend |
| EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD | Endpoint regional y credenciales SMTP de OCI Email Delivery |
| EMAIL_PORT, EMAIL_USE_TLS, EMAIL_USE_SSL | 587, True, False |
| DEFAULT_FROM_EMAIL | Remitente aprobado por OCI, también para errores |

Compose fuerza producción, DEBUG=False, db y Redis privados. No definas COMPOSE_PROJECT_NAME ni LIBRERIA_IMAGE salvo que hayas planificado reemplazarlos. Usa siempre el mismo directorio y proyecto. Para SELinux verifica el acceso de contenedor y Nginx al directorio de medios dedicado. Si está en enforcing, configura un contexto compartido compatible con la política instalada y revisa denegaciones AVC antes de continuar. No desactives SELinux ni cambies etiquetas de otros sitios.

```sh
cd ~/libreria-prod
sudo install -d -m 755 -o 10001 -g 10001 /srv/libreria/media
prod() { sudo docker compose --env-file .env.prod -f compose.prod.yaml "$@"; }
prod config --quiet
prod up -d --wait db redis
prod run --rm --no-deps web python manage.py migrate
prod run --rm --no-deps web python manage.py check --deploy
prod run --rm --no-deps web python manage.py crear_grupos
prod run --rm --no-deps web python manage.py cargar_catalogo
prod run --rm --no-deps web python manage.py createsuperuser
prod up -d web
prod ps
prod exec web id
curl -I -H 'Host: libreria.22130870.fs2.jcarlos19.com' -H 'X-Forwarded-Proto: https' http://127.0.0.1:8148/libros/
```

El arranque ejecuta collectstatic y Gunicorn. WhiteNoise sirve estáticos. El comando cargar_catalogo omite títulos ya existentes y genera cinco portadas en una base vacía. Comprueba las cinco imágenes. Nunca uses datos de cuentas demo en producción. Crea la cuenta docente mediante registro con correo acordado y verificación privada. Desde el administrador asígnala únicamente al grupo Catálogo, sin staff ni superusuario. Entrega el acceso por canal privado y verifica que puede gestionar libros.

### Nginx, TLS e integraciones

Instala solo el bloque propio después de comprobar que el archivo no existe. El bloque rechaza hosts ajenos que lleguen a él y limita media a portadas. Un host desconocido puede llegar al servidor predeterminado de la instancia. Comprueba su política por separado y pide autorización si falta rechazo global. La plantilla despliegue/rechazo-hosts.conf.example se mantiene inactiva. Solo con autorización específica, tras emitir el certificado y revisar nginx -T, evaluar su instalación separada. Verificar que no haya un default_server previo en cada socket, que los sitios que dependían del primer bloque tengan nombres explícitos, que las rutas de certificados y familias IP coincidan y que no se habiliten puertos nuevos. La plantilla cubre HTTP IPv4/IPv6 y HTTPS IPv4 de la instancia observada. En TLS se presenta el certificado antes de cerrar la solicitud HTTP. No instalar si hay conflicto ni cambiar virtual hosts ajenos. Probar nginx -t, dominios existentes, cliente sin Host y nombre ajeno antes y después. Ante una regresión retirar únicamente la plantilla nueva, validar y recargar con permiso.

```sh
sudo install -m 644 libreria.conf /etc/nginx/conf.d/libreria.conf
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d libreria.22130870.fs2.jcarlos19.com --redirect
sudo nginx -t
sudo cat /etc/nginx/conf.d/libreria.conf
sudo certbot renew --dry-run --cert-name libreria.22130870.fs2.jcarlos19.com
systemctl list-timers | grep certbot
```

La recarga afecta al proceso compartido y requiere autorización. Revisa el cambio de Certbot y comprueba que solo se tocó el sitio previsto. Verifica HTTP → HTTPS, el certificado, portadas y 404. Comprueba que el proxy sobrescribe X-Forwarded-Proto y que no existe bucle. Revisa HTTPS en los enlaces de confirmación y cookies Secure en el navegador.

- Conserva las aplicaciones y callbacks locales. Crea clientes web independientes de producción. En Google registra https://libreria.22130870.fs2.jcarlos19.com/cuentas/google/login/callback/ y en GitHub https://libreria.22130870.fs2.jcarlos19.com/cuentas/github/login/callback/ con la página inicial del dominio. Configura GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, GITHUB_CLIENT_ID y GITHUB_CLIENT_SECRET en .env.prod. Verifica ambos ingresos y el regreso a localhost con los clientes originales.
- En Stripe en modo de prueba registra https://libreria.22130870.fs2.jcarlos19.com/libros/stripe/webhook/ para checkout.session.completed y checkout.session.expired. Configura STRIPE_SECRET_KEY de prueba y STRIPE_WEBHOOK_SECRET del destino público, independiente del listener local. Aplica los cambios con `prod up -d web`. Completa una compra de prueba y verifica entrega 200, estado pagado y un solo correo al reenviar.
- Prueba registro y recuperación mediante OCI. Antes de arrancar Gunicorn, verifica el envío a soporte con `prod run --rm --no-deps web python manage.py shell -c 'from django.core.mail import mail_admins; mail_admins("Prueba privada", "Validación de alertas", fail_silently=False)'`. El envío real y la recepción siguen pendientes.
- Los servicios tienen restart unless-stopped. Comprueba `systemctl is-enabled docker nginx`. Si procede, habilita el arranque con `sudo systemctl enable docker nginx` previa autorización. Tras un reinicio acordado comprueba uptime, servicios activos, prod ps, check --deploy, TLS, catálogo, datos persistentes, portadas, ingreso, Mis compras y disponibilidad de los demás sitios. No reinicies la instancia para generar una captura sin permiso.

### Respaldo, descarga y restauración

Desde la cuenta normal, en ~/libreria-prod ejecuta `bash despliegue/respaldar.sh` durante un intervalo sin escrituras para mantener coherencia entre base y media. El script prueba docker info y recurre a sudo docker si el socket lo requiere. Para ejecución interactiva en Rocky valida sudo -v primero. No ejecutes todo el script con sudo, así se conserva HOME y la propiedad de los archivos. Genera una carpeta privada en ~/respaldos con base.dump, media.tar.gz y SHA256SUMS. Solo considera completa la ejecución con salida exitosa y manifiesto. En la Mac usa un directorio privado fuera del proyecto.

```sh
umask 077
mkdir -p ~/respaldos
scp -r rocky-libreria:respaldos/NOMBRE_EXACTO ~/respaldos/
cd ~/respaldos/NOMBRE_EXACTO
shasum -a 256 -c SHA256SUMS
```

Ensaya en un proyecto diferente con base vacía, puerto libre y MEDIA_DIR nuevo en su propio .env.prod. No sobrescribas el entorno activo. En el servidor define B como ruta absoluta del respaldo. Desde la carpeta de restauración ejecuta lo siguiente.

```sh
B="$HOME/respaldos/NOMBRE_EXACTO"
(cd "$B" && sha256sum -c SHA256SUMS)
rest() { sudo docker compose --env-file .env.prod -f compose.prod.yaml -p libreria-restauracion "$@"; }
rest up -d --wait db redis
rest exec -T db sh -ec 'pg_restore --exit-on-error --no-owner -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < "$B/base.dump"
rest run --rm -T --no-deps web tar xzf - -C /app/media < "$B/media.tar.gz"
rest run --rm --no-deps web python manage.py migrate
rest run --rm --no-deps web python manage.py check --deploy
rest up -d web
```

Comprueba recuentos y portadas antes de considerar cualquier sustitución. La prueba local restauró cinco libros en otra base y comparó los archivos extraídos byte a byte. La descarga desde Rocky sigue pendiente.

## Evidencias

En cada captura identifica entorno, fecha y commit. Recorta correos, nombres privados, enlaces con tokens, credenciales, paneles de configuración, cabeceras y valores de eventos. No incluyas archivos de respaldo en el PDF.

1. **SQL.** Mostrar libro y barra SQL en detalle y lista antes y después, con una captura adicional de lista fría. Adjuntar la tabla y el resultado de test_catalogo. Disponibles localmente en evidencias/final.
2. **Servidor.** Mostrar el comando prod run --rm --no-deps web python manage.py check --deploy completo y su salida. Investigar cualquier advertencia fuera de W005 y W021. Distinguir el ensayo local.
3. **HTTPS.** Capturar la barra del navegador en /libros/ y /ruta-inexistente/, certificado válido y respuesta 404 en Red.
4. **Correo.** Registrar una cuenta de prueba y mostrar asunto y dominio HTTPS del enlace recibido, ocultando identificadores y token. Confirmar el registro.
5. **Pago.** Mostrar Stripe en prueba con evento completed, hora, destino y HTTP 200. Comparar con /libros/mis-compras/ en producción, mismo título e importe pagado.
6. **Servicios.** Capturar prod ps, los puertos y el contenido de /etc/nginx/conf.d/libreria.conf tras Certbot. Verificar privacidad de db y redis.
7. **Respaldo.** Mostrar el script, salida de ejecución, tamaños en ~/respaldos, descarga local y verificación SHA256. Añadir resultado de restauración sin mostrar datos.
8. **Pruebas e historial.** Capturar pruebas completas en clon independiente, git status -sb y git log --oneline 8cd4152..HEAD. Adjuntar auditorías antes y después, revisión con compañero cuando ocurra y comprobación posterior al reinicio con uptime y servicios. Etiquetar como pendiente toda evidencia aún no obtenida.
