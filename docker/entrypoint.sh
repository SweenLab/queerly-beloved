#!/bin/sh
set -eu
export DJANGO_SECRET_KEY="$(cat /run/qb-secrets/django-secret)"
export POSTGRES_PASSWORD="$(cat /run/qb-secrets/db-password)"
export QB_UPLOAD_ROOT=/app/uploads
mkdir -p /app/uploads
chown qb:qb /app/uploads
if [ "${1:-}" = serve ]; then
  gosu qb python manage.py migrate --noinput
  gosu qb python manage.py show_setup_code
  exec gosu qb gunicorn queerly_beloved.wsgi:application --bind 0.0.0.0:8080 --workers 2 --timeout 60
fi
exec gosu qb "$@"
