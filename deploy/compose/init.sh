#!/bin/sh
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Crée les secrets manquants de la plateforme. N'écrase rien et n'affiche aucune valeur.
# Usage : deploy/compose/init.sh   (variables : EGEN_SECRETS_DIR, EGEN_BACKEND_IMAGE)
set -eu
cd "$(dirname "$0")"
DIR="${EGEN_SECRETS_DIR:-$PWD/secrets}"
case "$DIR" in /*) ;; *) DIR="$PWD/$DIR" ;; esac
IMAGE="${EGEN_BACKEND_IMAGE:-egen-agent-studio:local}"

docker image inspect "$IMAGE" >/dev/null 2>&1 \
    || DOCKER_BUILDKIT=1 docker build -f ../docker/backend.Dockerfile -t "$IMAGE" ../..

mkdir -p "$DIR/providers"
# Le dossier reste privé : les autres comptes de la machine ne peuvent pas atteindre les fichiers.
chmod 700 "$DIR"
# Lisible par l'utilisateur du conteneur, qui ne voit que ce sous-dossier.
chmod 755 "$DIR/providers"

docker run --rm --network none --user "$(id -u):$(id -g)" -v "$DIR:/out" --entrypoint python "$IMAGE" \
    -m egen.secrets generate --dir /out --db-host postgres
for name in redis_password grafana_password; do
    [ -e "$DIR/$name" ] || (umask 077; od -An -N32 -tx1 /dev/urandom | tr -d ' \n' > "$DIR/$name")
done
# Montés un à un dans les conteneurs, dont les utilisateurs diffèrent : lecture pour tous, dossier parent fermé.
chmod 444 "$DIR/database_url" "$DIR/app_encryption_key" "$DIR/postgres_password" "$DIR/redis_password" "$DIR/grafana_password"
echo "Secrets prêts dans $DIR. Sauvegarder app_encryption_key à part de la base."
