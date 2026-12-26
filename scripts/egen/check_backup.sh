#!/usr/bin/env bash
# Vérification de T2.9 : sauvegarde → destruction → restauration → intégrité et exécution d'un agent.
# Prérequis : Docker, Compose v2, images construites. DÉTRUIT le projet « egen-backup-check ».
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
C="$ROOT/deploy/compose"
WORK="$(mktemp -d)"
chmod 755 "$WORK"
export EGEN_SECRETS_DIR="$WORK/secrets" EGEN_WEB_PORT=18090 COMPOSE_PROJECT_NAME=egen-backup-check
export COMPOSE_FILE="$C/compose.yml:$ROOT/scripts/egen/check_compose.fake-model.yml"
BACKUPS="$WORK/backups"

fail() {
  docker compose logs --no-color --tail 80 || true
  echo "::error title=check_backup::$1 $(docker compose logs --no-color --tail 200 2>/dev/null | grep -iE 'error|denied|fatal' | tail -4 | cut -c1-200 | tr '\n' ' ')"
  exit 1
}
ok() { echo "OK     $1"; }
cleanup() { docker compose down -v --remove-orphans >/dev/null 2>&1 || true; rm -rf "$WORK" 2>/dev/null || sudo -n rm -rf "$WORK" || true; }
trap cleanup EXIT

smoke() {  # le jeton créé avant la sauvegarde doit rester valable après la restauration
  docker compose exec -T -e SMOKE_TOKEN="$TOKEN" -e SMOKE_BASE=http://frontend:8080 -e PYTHONPATH=/app/backend api \
    python /x/scripts/egen/baseline/smoke_baseline.py || fail "$1"
}
sql() { docker compose exec -T postgres psql -U langconfig -d langconfig -Atc "$1"; }
counts() {
  for table in $(sql "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"); do
    echo "$table=$(sql "SELECT count(*) FROM \"$table\"")"
  done
}

"$C/init.sh" >/dev/null || fail "init.sh"
printf 'fake-key\n' > "$EGEN_SECRETS_DIR/providers/openai_api_key"
chmod 444 "$EGEN_SECRETS_DIR/providers/openai_api_key"
docker compose up -d --wait --wait-timeout 420 || fail "démarrage"
TOKEN="$(docker compose exec -T api python -m egen.identity create --name check --scopes admin 2>/dev/null | tail -1)"
[[ "$TOKEN" == egen_* ]] || fail "création du jeton"
smoke "données initiales"
for volume in data backend/outputs backend/storage; do
  docker compose exec -T api sh -c "echo temoin-$volume > '/app/$volume/temoin egen.txt'" || fail "témoin $volume"
done

backup="$("$C/backup.sh" --keep 2 "$BACKUPS")" || fail "sauvegarde"
[ "$(docker compose ps --status running --services | grep -cxE 'api|worker|scheduler|frontend')" = 4 ] || fail "rôles non relancés après la sauvegarde"
docker compose stop frontend api worker scheduler >/dev/null 2>&1
counts > "$WORK/before.txt"
grep -q '^agent_templates=\|^deep_agent_templates=\|=[1-9]' "$WORK/before.txt" || fail "base vide : rien à vérifier"
ok "sauvegarde faite, rôles relancés"

docker compose down -v >/dev/null 2>&1
ok "installation détruite (base et volumes)"

# Refus AVANT toute écriture : sauvegarde altérée, puis mauvaise clé.
cp -a "$backup" "$WORK/altered"; echo x >> "$WORK/altered/database.dump"
"$C/restore.sh" "$WORK/altered" --yes >"$WORK/refus.log" 2>&1 && fail "sauvegarde altérée acceptée"
grep -q 'altérée' "$WORK/refus.log" || fail "refus inattendu : $(tail -1 "$WORK/refus.log")"
cp -a "$EGEN_SECRETS_DIR" "$WORK/secrets.keep"
chmod 600 "$EGEN_SECRETS_DIR/app_encryption_key"; echo autre > "$EGEN_SECRETS_DIR/app_encryption_key"; chmod 444 "$EGEN_SECRETS_DIR/app_encryption_key"
"$C/restore.sh" "$backup" --yes >"$WORK/refus.log" 2>&1 && fail "clé différente acceptée"
grep -q 'clé de chiffrement' "$WORK/refus.log" || fail "refus inattendu : $(tail -1 "$WORK/refus.log")"
cp -f "$WORK/secrets.keep/app_encryption_key" "$EGEN_SECRETS_DIR/app_encryption_key"
ok "sauvegarde altérée et mauvaise clé refusées"

"$C/restore.sh" "$backup" --yes || fail "restauration"
docker compose stop frontend api worker scheduler >/dev/null 2>&1
counts > "$WORK/after.txt"
# Les journaux de planification ou de file peuvent bouger au redémarrage : aucune table ne doit avoir perdu de lignes.
while IFS='=' read -r table before; do
  after="$(grep "^$table=" "$WORK/after.txt" | cut -d= -f2)"
  [ -n "$after" ] && [ "$after" -ge "$before" ] || fail "intégrité : $table $before -> ${after:-absente}"
done < "$WORK/before.txt"
docker compose up -d --wait --wait-timeout 300 || fail "redémarrage"
for volume in data backend/outputs backend/storage; do
  [ "$(docker compose exec -T api cat "/app/$volume/temoin egen.txt")" = "temoin-$volume" ] || fail "fichier perdu : $volume"
done
ok "intégrité : lignes de toutes les tables et fichiers retrouvés"
smoke "exécution après restauration"
ok "agent et workflow exécutés après restauration"

# Rétention : au plus 2 sauvegardes conservées, un dossier étranger intact.
mkdir -p "$BACKUPS/a-moi"
for _ in 1 2; do sleep 1; "$C/backup.sh" --online --keep 2 "$BACKUPS" >/dev/null || fail "sauvegarde en ligne"; done
[ "$(find "$BACKUPS" -maxdepth 1 -name 'egen-*' | wc -l)" = 2 ] && [ -d "$BACKUPS/a-moi" ] && [ ! -e "$backup" ] || fail "rétention"
ok "rétention"
