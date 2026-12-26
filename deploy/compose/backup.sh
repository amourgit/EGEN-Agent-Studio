#!/usr/bin/env bash
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
# Sauvegarde la base et les volumes de travail (T2.9).
# Usage : backup.sh [--online] [--keep N] [dossier]
#   --online  ne pas arrêter les rôles (base cohérente, fichiers éventuellement en cours d'écriture)
#   --keep N  nombre de sauvegardes conservées (défaut 7, 0 = toutes)
set -euo pipefail
umask 077
. "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

online=false keep=7 root="$HERE/backups"
while [ $# -gt 0 ]; do
  case "$1" in
    --online) online=true ;;
    --keep) [[ "${2:-}" =~ ^[0-9]+$ ]] || die "--keep attend un nombre"; keep="$2"; shift ;;
    -*) die "option inconnue : $1" ;;
    *) root="$1" ;;
  esac
  shift
done
[ -f "$SECRETS_DIR/app_encryption_key" ] || die "clé de chiffrement introuvable dans $SECRETS_DIR"
compose ps --status running --services | grep -qx postgres || die "le service postgres n'est pas démarré"

name="egen-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$root"
target="$root/$name" work="$root/.$name.partial"
[ ! -e "$target" ] || die "$target existe déjà"
mkdir "$work"
stopped=()
restart() {
  status=$?
  [ ${#stopped[@]} -eq 0 ] || compose start "${stopped[@]}" >/dev/null 2>&1 || echo "Attention : redémarrer les services : ${stopped[*]}" >&2
  rm -rf "$work"
  exit $status
}
trap restart EXIT

if [ "$online" = false ]; then
  mapfile -t stopped < <(running_roles)
  [ ${#stopped[@]} -eq 0 ] || compose stop "${stopped[@]}" >/dev/null 2>&1
fi
compose exec -T postgres pg_dump -U langconfig -d langconfig --format=custom > "$work/database.dump"
on_volumes tar -C /app -czf - "${VOLUMES[@]}" > "$work/volumes.tar.gz"
compose exec -T postgres pg_restore --list < "$work/database.dump" > /dev/null || die "dump de base illisible"
tar -tzf "$work/volumes.tar.gz" > /dev/null || die "archive des volumes illisible"
key_fingerprint > "$work/key.sha256"
(cd "$work" && sha256sum database.dump volumes.tar.gz key.sha256 > SHA256SUMS)
mv "$work" "$target"

if [ "$keep" -gt 0 ]; then
  # Ne supprime que des dossiers créés par ce script (nom daté et empreintes).
  find "$root" -mindepth 1 -maxdepth 1 -type d -name 'egen-????????T??????Z' | sort -r | tail -n +$((keep + 1)) |
    while read -r old; do if [ -f "$old/SHA256SUMS" ]; then rm -rf "$old"; fi; done
fi
echo "$target"
