#!/usr/bin/env bash
# Respaldo diario: base de datos PostgreSQL + carpeta media (fotos). Conserva los últimos 14 días en ~/respaldos.
# Cron (crontab -e):  30 2 * * * bash $HOME/cristorey/deploy/respaldo.sh >> $HOME/respaldos/respaldo.log 2>&1
set -euo pipefail
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DESTINO="${HOME}/respaldos"
mkdir -p "${DESTINO}"
set -a; source "${APP_DIR}/.env"; set +a
FECHA="$(date +%Y%m%d_%H%M)"
PGPASSWORD="${DB_PASSWORD}" pg_dump -h "${DB_HOST:-localhost}" -U "${DB_USER}" "${DB_NAME}" | gzip > "${DESTINO}/db_${FECHA}.sql.gz"
tar -czf "${DESTINO}/media_${FECHA}.tar.gz" -C "${APP_DIR}" media 2>/dev/null || true
find "${DESTINO}" -type f -mtime +14 -delete
echo "Respaldo listo: ${DESTINO} (${FECHA})"
# Para restaurar:  gunzip -c db_FECHA.sql.gz | PGPASSWORD=... psql -h localhost -U cristorey cristorey
