#!/bin/bash

set -o errexit
set -o pipefail
set -o nounset

python manage.py migrate
#python manage.py collectstatic
#uvicorn newmoon.asgi:application --host 0.0.0.0 --reload
# python -m debugpy --wait-for-client --listen 0.0.0.0:5678 manage.py runserver 0.0.0.0:8000
python manage.py runserver 0.0.0.0:8000