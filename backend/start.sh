#!/usr/bin/env bash
set -e

echo "→ Migrations de la base de données"
python manage.py migrate --noinput

if [ "${SEED_DEMO:-False}" = "True" ]; then
  echo "→ Initialisation des données de démonstration"
  python manage.py seed_demo || echo "Seed demo ignoré (déjà présent ou erreur non bloquante)"
fi

echo "→ Démarrage de Gunicorn"
exec gunicorn config.wsgi:application \
  --bind "0.0.0.0:${PORT:-8000}" \
  --workers "${WEB_CONCURRENCY:-3}" \
  --timeout 120 \
  --access-logfile -
