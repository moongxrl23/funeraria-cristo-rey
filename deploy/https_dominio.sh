#!/usr/bin/env bash
# Activa HTTPS con Let's Encrypt para tu dominio (el dominio ya debe apuntar a la IP de la instancia y el puerto 443 estar abierto).
# Uso:  bash deploy/https_dominio.sh www.tudominio.cl tu@correo.cl
set -euo pipefail
DOMINIO="${1:?Falta el dominio. Uso: bash deploy/https_dominio.sh www.tudominio.cl tu@correo.cl}"
CORREO="${2:?Falta el correo para avisos del certificado}"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d "${DOMINIO}" -m "${CORREO}" --agree-tos --no-eff-email --redirect --non-interactive

# Django: reconoce el dominio, cookies seguras y origen HTTPS de confianza
sed -i "s/^DJANGO_HTTPS=.*/DJANGO_HTTPS=True/" "${APP_DIR}/.env"
grep -q "${DOMINIO}" "${APP_DIR}/.env" || sed -i "s#^DJANGO_ALLOWED_HOSTS=.*#&,${DOMINIO}#" "${APP_DIR}/.env"
sed -i "s#^DJANGO_CSRF_TRUSTED_ORIGINS=.*#&,https://${DOMINIO}#" "${APP_DIR}/.env"
sed -i "s#^DJANGO_CSRF_TRUSTED_ORIGINS=,#DJANGO_CSRF_TRUSTED_ORIGINS=#" "${APP_DIR}/.env"
sudo systemctl restart cristorey
echo "Listo: https://${DOMINIO}/"
echo "Para cobrar con Webpay real completa TRANSBANK_ENV=production, TRANSBANK_COMMERCE_CODE y TRANSBANK_API_KEY en ${APP_DIR}/.env y reinicia: sudo systemctl restart cristorey"
