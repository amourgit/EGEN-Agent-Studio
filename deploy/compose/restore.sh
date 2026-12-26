#!/usr/bin/env bash
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Restaure une sauvegarde de backup.sh. REMPLACE la base et les volumes de travail (T2.9).
# Usage : restore.sh <dossier-de-sauvegarde> --yes [--other-key]
#   --other-key  accepter une clé de chiffrement différente (les secrets enregistrés en base seront à ressaisir)
set -euo pipefail
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

source="" yes=false other_key=false
for arg in "$@"; do
  case "$arg" in
    --yes) yes=true ;;
    --other-key) other_key=true ;;
    -*) die "option inconnue : $arg" ;;
    *) source="$arg" ;;
  esac
done
# Tous les contrôles ont lieu AVANT la moindre destruction.
[ -n "$source" ] && [ -d "$source" ] || die "indiquer le dossier de la sauvegarde"
[ "$yes" = true ] || die "la base et les volumes seront remplacés : confirmer avec --yes"
for file in database.dump volumes.tar.gz key.sha256 SHA256SUMS; do
  [ -f "$source/$file" ] || die "sauvegarde incomplète : $file absent"
done
(cd "$source" && sha256sum --quiet -c SHA256SUMS) || die "sauvegarde altérée : empreintes incorrectes"
[ -f "$SECRETS_DIR/app_encryption_key" ] || die "aucune clé dans $SECRETS_DIR : y replacer la clé sauvegardée"
if [ "$(key_fingerprint)" != "$(cat "$source/key.sha256")" ] && [ "$other_key" = false ]; then
  die "la clé de chiffrement diffère de celle de la sauvegarde (voir --other-key)"
fi

compose up -d --wait postgres
compose stop "${ROLES[@]}" >/dev/null 2>&1 || true
compose exec -T postgres dropdb -U langconfig --if-exists --force langconfig
compose exec -T postgres createdb -U langconfig -O langconfig langconfig
compose exec -T postgres pg_restore -U langconfig -d langconfig --exit-on-error --no-owner < "$source/database.dump"
on_volumes sh -c "cd /app && find ${VOLUMES[*]} -mindepth 1 -delete"
on_volumes tar -C /app -xzf - < "$source/volumes.tar.gz"
# `up` relance `migrate` (mise à niveau si la sauvegarde vient d'une version antérieure) puis les rôles.
compose up -d --wait --wait-timeout 300
echo "Restauration terminée depuis $source."
