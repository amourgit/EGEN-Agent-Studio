#!/bin/sh
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Valide la configuration d'exécution, génère la configuration nginx dans /tmp, puis démarre nginx.
# Les valeurs sont validées strictement : elles sont insérées dans un fichier de configuration.
set -eu

UPSTREAM="${EGEN_API_UPSTREAM:-}"
PORT="${PORT:-8080}"
MAX_BODY="${EGEN_WEB_MAX_BODY:-100m}"
TEMPLATE="${EGEN_WEB_TEMPLATE:-/etc/egen/nginx.conf.template}"
WEB_ROOT="${EGEN_WEB_ROOT:-/usr/share/nginx/html}"
MIME_TYPES="${EGEN_WEB_MIME_TYPES:-/etc/nginx/mime.types}"
OUT=/tmp/egen-nginx.conf

fail() { echo "Erreur : $1" >&2; exit 2; }
# Une seule ligne, entièrement conforme à l'expression.
matches() {
    [ "$(printf '%s' "$1" | wc -l)" -eq 0 ] && printf '%s' "$1" | grep -Eq "^($2)\$"
}

[ -n "$UPSTREAM" ] || fail "EGEN_API_UPSTREAM est obligatoire (exemple : http://api:8780)."
UPSTREAM="${UPSTREAM%/}"
matches "$UPSTREAM" 'https?://([A-Za-z0-9._-]+|\[[0-9A-Fa-f:]+\])(:[0-9]{1,5})?' \
    || fail "EGEN_API_UPSTREAM doit être de la forme http(s)://hôte[:port], sans chemin ni identifiants."
matches "$PORT" '[0-9]{1,5}' || fail "PORT doit être un numéro de port."
matches "$MAX_BODY" '[0-9]{1,6}[kKmMgG]?' || fail "EGEN_WEB_MAX_BODY doit être une taille (exemple : 100m)."

TRUSTED="${EGEN_WEB_TRUSTED_PROXY:-}"
TRUSTED_GEO=""
REAL_IP=""
if [ -n "$TRUSTED" ]; then
    matches "$TRUSTED" '([0-9]{1,3}\.){3}[0-9]{1,3}' || fail "EGEN_WEB_TRUSTED_PROXY doit être une adresse IPv4."
    TRUSTED_GEO="$TRUSTED 1;"
    REAL_IP="set_real_ip_from $TRUSTED; real_ip_header X-Forwarded-For;"
fi

# Résolveur DNS du conteneur ; inutile si l'hôte est une adresse ou « localhost ».
HOST="${UPSTREAM#*://}"
HOST="${HOST%:*}"
RESOLVER=""
if ! matches "$HOST" '[0-9.]+|localhost|\[.*'; then
    SERVERS="$(awk '$1 == "nameserver" { print ($2 ~ /:/) ? "[" $2 "]" : $2 }' /etc/resolv.conf | tr '\n' ' ')"
    [ -n "$SERVERS" ] || fail "aucun serveur DNS dans /etc/resolv.conf."
    RESOLVER="resolver ${SERVERS}valid=10s;"
elif [ "$HOST" = localhost ]; then
    UPSTREAM="$(printf '%s' "$UPSTREAM" | sed 's#://localhost#://127.0.0.1#')"
fi

sed -e "s#@@UPSTREAM@@#$UPSTREAM#" -e "s#@@TRUSTED_GEO@@#$TRUSTED_GEO#" -e "s#@@REAL_IP@@#$REAL_IP#" -e "s#@@RESOLVER@@#$RESOLVER#" -e "s#@@PORT@@#$PORT#" \
    -e "s#@@MAX_BODY@@#$MAX_BODY#" -e "s#@@WEB_ROOT@@#$WEB_ROOT#" -e "s#@@MIME_TYPES@@#$MIME_TYPES#" \
    "$TEMPLATE" > "$OUT"

exec nginx -e /dev/stderr -c "$OUT" -g 'daemon off;'
