#!/bin/sh
set -eu
python manage.py collectstatic --noinput
exec gunicorn libreria.wsgi:application --bind 0.0.0.0:8000 --no-control-socket --workers 1 --threads 2 --worker-class gthread --timeout 60
