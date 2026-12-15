#!/usr/bin/env bash
# Actualiza el sitio tras subir código nuevo (git pull o copiar archivos): dependencias, migraciones, estáticos y reinicio.
set -euo pipefail
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${APP_DIR}"
set -a; source .env; set +a
venv/bin/pip install -r requirements.txt
venv/bin/python manage.py migrate --noinput
venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart cristorey
echo "Actualizado."
