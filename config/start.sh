#!/bin/sh
set -eu

python manage.py migrate --noinput
python manage.py collectstatic --noinput --verbosity 0
exec gunicorn config.wsgi:application --bind "0.0.0.0:$WEB_PORT" --workers "$WEB_WORKERS"
