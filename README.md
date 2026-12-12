# Librería con PostgreSQL

Práctica 10 de Frameworks de Software II. Proyecto base en Django 5.2 LTS con PostgreSQL 18 y un usuario personalizado.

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
docker compose exec web python manage.py createsuperuser
docker compose ps
```

Abre [el administrador local](http://127.0.0.1:8000/admin/) e inicia sesión. En **Cuentas → Usuarios** puedes crear y editar usuarios. El formulario admite una fecha de nacimiento opcional.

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

Las pruebas usan una base temporal en PostgreSQL. Cubren el modelo, el hash de contraseñas, los formularios y las operaciones de creación y edición desde el administrador.
