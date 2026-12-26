# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Fonctions communes à la sauvegarde et à la restauration (T2.9). À charger avec « . ».
# shellcheck shell=bash disable=SC2034
# Variables Compose honorées : COMPOSE_FILE, COMPOSE_PROJECT_NAME. Secrets : EGEN_SECRETS_DIR.
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export COMPOSE_FILE="${COMPOSE_FILE:-$HERE/compose.yml}"
SECRETS_DIR="${EGEN_SECRETS_DIR:-$HERE/secrets}"
# Volumes de travail, sauvegardés et restaurés ensemble (chemins relatifs à /app).
VOLUMES=(data backend/outputs backend/storage)
ROLES=(frontend api worker scheduler)

die() { echo "Erreur : $1" >&2; exit 1; }
compose() { docker compose "$@"; }
# Commande sur les volumes, dans l'image du backend, sans démarrer l'application.
# `never` : aucune construction d'image ne doit s'inviter dans le flux d'une archive.
on_volumes() { EGEN_PULL_POLICY=never compose run --rm --no-deps -T --entrypoint "$1" migrate "${@:2}"; }
# Empreinte de la clé de chiffrement (256 bits aléatoires : l'empreinte ne permet pas de la retrouver).
key_fingerprint() { sha256sum "$SECRETS_DIR/app_encryption_key" | cut -d' ' -f1; }
running_roles() { compose ps --status running --services | grep -xF -f <(printf '%s\n' "${ROLES[@]}") || true; }
