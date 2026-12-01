#!/bin/sh
set -e

python manage.py migrate --noinput

# Development serves static files through runserver; production needs them
# collected for WhiteNoise.
if [ "${DJANGO_SETTINGS_MODULE}" = "config.settings.prod" ]; then
    python manage.py collectstatic --noinput
fi

exec "$@"
