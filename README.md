# Librería · Proyecto de la Unidad 3

Proyecto de Frameworks de Software II que continúa la Práctica 10. Usa Python 3.13, Django 5.2 LTS, PostgreSQL 18, psycopg 3.3, Bootstrap 5.3 por CDN y crispy forms.

## Requisitos

- Docker Desktop en ejecución, Docker Engine 29 o posterior y Docker Compose v5.
- Puerto 8000 disponible. Cambia `WEB_PORT` en `.env` si ya está ocupado.

## Primer arranque

```sh
git clone https://github.com/soofigw/libreria.git
cd libreria
cp .env.ejemplo .env
```

Sustituye los valores de ejemplo de `DJANGO_SECRET_KEY` y `POSTGRES_PASSWORD` en `.env` antes de iniciar el proyecto. Conserva la contraseña de PostgreSQL mientras reutilices el volumen inicializado. El archivo `.env` se excluye de Git.

```sh
docker compose up -d --build --wait
docker compose exec web python manage.py migrate
docker compose ps
```

Abre [Librería](http://127.0.0.1:8000/) para visitar Inicio y Acerca de, registrarte e iniciar sesión. El registro acepta fecha de nacimiento opcional. El menú de cuenta permite cerrar sesión mediante POST.

Para administrar usuarios, crea primero una cuenta de administración con `docker compose exec web python manage.py createsuperuser`. Abre [el administrador local](http://127.0.0.1:8000/admin/) e inicia sesión. En **Cuentas → Usuarios** puedes crear y editar usuarios. El formulario admite una fecha de nacimiento opcional.

## Servicios y migraciones

El servicio `web` ejecuta Django en `0.0.0.0:8000` dentro del contenedor. Compose publica ese puerto en la interfaz local de la Mac y monta el código en `/app`. El servicio `db` usa `postgres:18` y permanece en la red de Compose. Su comprobación de salud usa `pg_isready` por TCP. El volumen `postgres_data` se monta en `/var/lib/postgresql` y conserva los registros al recrear los contenedores.

`cuentas.0001_initial` crea `UsuarioPersonalizado`, configurado como `AUTH_USER_MODEL` desde el inicio. `cuentas.0002_usuario_fecha_nacimiento` añade el campo opcional. Después de cambios futuros al modelo, genera las migraciones, revísalas y aplícalas.

```sh
docker compose exec web python manage.py makemigrations
docker compose exec web python manage.py migrate
docker compose exec web python manage.py showmigrations cuentas
```

## Consolas y pruebas

```sh
docker compose exec web sh
docker compose exec web python manage.py shell
docker compose exec db sh -c 'exec psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

En `psql` ejecuta `\dt` para listar tablas, `\d cuentas_usuariopersonalizado` para ver las columnas y `\q` para salir.

```sh
docker compose exec web python manage.py test
```

Las pruebas usan una base temporal en PostgreSQL. Cubren el usuario personalizado, los formularios, el administrador, las rutas públicas, las plantillas, el pie de página y la sesión.

## Comprobaciones

```sh
docker compose exec web python manage.py check
docker compose exec web python manage.py makemigrations --check --dry-run
docker compose exec web python manage.py test -v 2
docker compose exec web python manage.py findstatic paginas/css/acerca_de.css -v 2
docker compose exec web python manage.py collectstatic --noinput
```

Los estáticos globales viven en `static/`. La hoja de Acerca de está en `paginas/static/paginas/css/`. Los archivos recopilados en `staticfiles/` se excluyen de Git. El entorno local sirve los estáticos de origen con `DJANGO_DEBUG=True`.

## Verificación desde un clon independiente

Desde el proyecto original ejecuta `docker compose down` para liberar el puerto y conservar los datos. Clona el repositorio en otra carpeta y prepara su propio `.env` a partir de la plantilla con valores de desarrollo nuevos.

```sh
git clone https://github.com/soofigw/libreria.git libreria-prueba-final
cd libreria-prueba-final
cp .env.ejemplo .env
# Edita .env para configurar la clave de Django y la contraseña de PostgreSQL.
docker compose up -d --build
docker compose exec web python manage.py migrate
docker compose exec web python manage.py test
```

Abre Inicio y Acerca de para comprobar la aplicación. Comprueba con `docker compose volumes` que el volumen del clon pertenece al proyecto `libreria-prueba-final`. Desde ese clon ejecuta `docker compose down -v` para borrar su base de prueba. Regresa al proyecto original y ejecuta `docker compose up -d`.
