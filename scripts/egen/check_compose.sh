#!/usr/bin/env bash
# Vérification de T2.4 : installation depuis zéro, plateforme fonctionnelle (agent, flux, workflow via l'interface),
# limite de débit par utilisateur, absence de fuite de secrets, et chaque profil seul.
# Prérequis : Docker, Compose v2, curl, images déjà construites ou constructibles. DÉTRUIT le projet « egen-check ».
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
WORK="$(mktemp -d)"
chmod 755 "$WORK"
export EGEN_SECRETS_DIR="$WORK/secrets" EGEN_WEB_PORT=18080 EGEN_PROXY_PORT=18443 EGEN_GRAFANA_PORT=13000
BASE=(docker compose -p egen-check -f "$ROOT/deploy/compose/compose.yml")
FAKE=("${BASE[@]}" -f "$ROOT/scripts/egen/check_compose.fake-model.yml")
ALL=(--profile redis --profile local-models --profile observability --profile proxy)

fail() {
  echo "::error title=check_compose::$1 $("${FAKE[@]}" "${ALL[@]}" ps -a --format '{{.Service}}={{.State}}/{{.ExitCode}}' 2>/dev/null | tr '\n' ' ')"
  "${FAKE[@]}" "${ALL[@]}" logs --tail 60 || true
  echo "::error title=journaux::$("${FAKE[@]}" "${ALL[@]}" logs --no-color --tail 200 2>/dev/null | grep -iE 'error|denied|fatal|refus' | tail -6 | cut -c1-200 | tr '\n' ' ')"
  exit 1
}
ok() { echo "OK     $1"; }
cleanup() { "${FAKE[@]}" "${ALL[@]}" down -v --remove-orphans >/dev/null 2>&1 || true; sudo -n rm -rf "$WORK" 2>/dev/null || rm -rf "$WORK" || true; }
trap cleanup EXIT

"$ROOT/deploy/compose/init.sh" || fail "init.sh"
"$ROOT/deploy/compose/init.sh" >/dev/null || fail "init.sh relancé"
"${BASE[@]}" up -d --wait --wait-timeout 420 || fail "démarrage sans profil"
ok "installation depuis zéro : la plateforme démarre"
curl -fsS "http://127.0.0.1:$EGEN_WEB_PORT/health/" >/dev/null || fail "API injoignable via l'interface"
"${BASE[@]}" down >/dev/null 2>&1

printf 'fake-key\n' > "$EGEN_SECRETS_DIR/providers/openai_api_key"
chmod 444 "$EGEN_SECRETS_DIR/providers/openai_api_key"
"${FAKE[@]}" up -d --wait --wait-timeout 420 || fail "redémarrage avec le faux modèle"
"${FAKE[@]}" exec -T -e SMOKE_BASE=http://frontend:8080 -e PYTHONPATH=/app/backend api \
  python /x/scripts/egen/baseline/smoke_baseline.py || fail "test de fumée (agent, flux, workflow) via l'interface"
ok "agent, flux d'événements et workflow exécutés à travers l'interface"

# Deux utilisateurs distincts (deux conteneurs) : compteurs distincts, en-tête falsifié sans effet.
client() {  # <dernier octet de l'adresse> <expression>
  docker run --rm --network egen-check_web --ip "172.30.250.$1" --entrypoint python "${EGEN_BACKEND_IMAGE:-egen-agent-studio:local}" -c "
import urllib.request, urllib.error
def code(headers):
    try: return urllib.request.urlopen(urllib.request.Request('http://frontend:8080/api/projects/', headers=headers), timeout=10).status
    except urllib.error.HTTPError as e: return e.code
print($2)"
}
[ "$(client 201 "[code({'X-Forwarded-For': '198.51.100.%d' % i}) for i in range(75)].count(429) > 0 and 'limite'")" = limite ] \
  || fail "la limite de débit est contournable ou absente"
[ "$(client 202 "code({})")" = 200 ] || fail "deux utilisateurs partagent le même compteur de débit"
ok "limite de débit par utilisateur, non contournable par en-tête"

for id in $("${FAKE[@]}" ps -aq); do
  for name in database_url app_encryption_key postgres_password; do
    ! { docker inspect "$id"; docker logs "$id" 2>&1; } | grep -qF -- "$(cat "$EGEN_SECRETS_DIR/$name")" || fail "secret $name visible"
  done
done
ok "aucun secret dans docker inspect ni dans les journaux"
"${FAKE[@]}" down -v >/dev/null 2>&1

for profile in redis local-models observability proxy; do
  "${BASE[@]}" --profile "$profile" up -d --wait --wait-timeout 420 || fail "profil $profile"
  sleep 15
  stopped="$("${BASE[@]}" --profile "$profile" ps -a --format '{{.Service}} {{.State}}' | grep -v '^migrate ' | grep -v ' running$' || true)"
  [ -z "$stopped" ] || fail "profil $profile : $stopped"
  case "$profile" in
    observability) curl -fsS --retry 20 --retry-delay 3 --retry-all-errors "http://127.0.0.1:$EGEN_GRAFANA_PORT/api/health" >/dev/null || fail "Grafana"
      curl -fsS -u "admin:$(cat "$EGEN_SECRETS_DIR/grafana_password")" "http://127.0.0.1:$EGEN_GRAFANA_PORT/api/datasources" | grep -q Loki || fail "Grafana : mot de passe ou sources" ;;
    proxy) curl -fsSk --retry 10 --retry-delay 2 --retry-all-errors "https://localhost:$EGEN_PROXY_PORT/health/" >/dev/null || fail "proxy TLS" ;;
  esac
  ok "profil $profile seul"
  "${BASE[@]}" --profile "$profile" down -v >/dev/null 2>&1
done
