#!/bin/bash

set -o errexit
set -o pipefail
set -o nounset


python manage.py migrate

python manage.py collectstatic --noinput
# python manage.py collectstatic
#uvicorn newmoon.asgi:application --host 0.0.0.0:5000 --reload
#/usr/local/bin/gunicorn config.wsgi --bind 0.0.0.0:5000 --chdir=/app
#gunicorn newmoon.asgi:application -k uvicorn.workers.UvicornWorker
#gunicorn newmoon.asgi --bind 0.0.0.0:5000 -w 2 -k uvicorn.workers.UvicornWorker
#gunicorn newmoon.wsgi --bind 0.0.0.0:5000 -w 2
gunicorn newmoon.wsgi --config /app/deploy/production/_compose/django/gunicorn_config.py