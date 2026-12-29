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
mint() { "${FAKE[@]}" exec -T api python -m egen.identity create --name "$1" --scopes admin 2>/dev/null | tail -1; }
TOKEN_A="$(mint check-a)"
TOKEN_B="$(mint check-b)"
[[ "$TOKEN_A" == egen_* && "$TOKEN_B" == egen_* ]] || fail "création des jetons"
web="http://127.0.0.1:$EGEN_WEB_PORT"
[ "$(curl -s -o /dev/null -w '%{http_code}' "$web/api/projects/")" = 401 ] || fail "l'API répond sans authentification"
[ "$(curl -s -o /dev/null -w '%{http_code}' -c "$WORK/jar" -H "Authorization: Bearer $TOKEN_A" -H "Origin: $web" -X POST "$web/api/auth/session")" = 204 ] \
  || fail "connexion du navigateur"
curl -fsS -b "$WORK/jar" "$web/api/projects/" >/dev/null || fail "le cookie de session n'ouvre pas l'API"
curl -fsS -b "$WORK/jar" "$web/v1/approvals?state=pending" >/dev/null || fail "le cookie de session n'ouvre pas /v1"
ok "sans jeton : refus ; connexion par cookie à travers l'interface"
TOKEN_R="$("${FAKE[@]}" exec -T api python -m egen.identity create --name lecteur --scopes read 2>/dev/null | tail -1)"
curl -fsS -H "Authorization: Bearer $TOKEN_R" "$web/api/projects/" >/dev/null || fail "lecture refusée au jeton de lecture"
[ "$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $TOKEN_R" -H 'Content-Type: application/json' -d '{"name":"x"}' "$web/api/projects/")" = 403 ] \
  || fail "un jeton de lecture peut écrire"
[ "$("${FAKE[@]}" exec -T postgres psql -U langconfig -d langconfig -Atc "SELECT count(*) FROM egen_audit_log WHERE subject='service:lecteur' AND NOT allowed")" = 1 ] \
  || fail "refus absent du journal d'audit"
ok "portées : lecture permise, écriture refusée et journalisée"
manifest="{\"manifest\": $(cat "$ROOT/docs/egen/connecteurs/exemples/annuaire.json")}"
[ "$(curl -s -o /dev/null -w '%{http_code}' "$web/v1/connectors")" = 401 ] || fail "/v1 répond sans authentification"
[ "$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer $TOKEN_A" -H 'Content-Type: application/json' -d "$manifest" "$web/v1/connectors")" = 201 ] \
  || fail "enregistrement d'un connecteur"
curl -fsS -H "Authorization: Bearer $TOKEN_A" "$web/v1/connectors" | grep -q annuaire || fail "connecteur absent de la liste"
ok "connecteur enregistré et listé à travers l'interface"
"${FAKE[@]}" exec -T -e SMOKE_TOKEN="$TOKEN_A" -e SMOKE_BASE=http://frontend:8080 -e PYTHONPATH=/app/backend api \
  python /x/scripts/egen/baseline/smoke_baseline.py || fail "test de fumée (agent, flux, workflow) via l'interface"
ok "agent, flux d'événements et workflow exécutés à travers l'interface"

# La limite suit le jeton : ni l'adresse ni un en-tête ne permettent de la contourner, et deux jetons sont indépendants.
client() {  # <dernier octet de l'adresse> <jeton> <expression>
  docker run --rm --network egen-check_web --ip "172.30.250.$1" --entrypoint python "${EGEN_BACKEND_IMAGE:-egen-agent-studio:local}" -c "
import urllib.request, urllib.error
def code(headers):
    headers = {'Authorization': 'Bearer $2', **headers}
    try: return urllib.request.urlopen(urllib.request.Request('http://frontend:8080/api/projects/', headers=headers), timeout=10).status
    except urllib.error.HTTPError as e: return e.code
print($3)"
}
[ "$(client 201 "$TOKEN_B" "429 in [code({'X-Forwarded-For': '198.51.100.%d' % i}) for i in range(75)] and 'limite'")" = limite ] \
  || fail "la limite de débit est contournable ou absente"
[ "$(client 202 "$TOKEN_B" "code({})")" = 429 ] || fail "changer d'adresse contourne la limite"
[ "$(client 203 "$(mint check-c)" "code({})")" = 200 ] || fail "deux jetons partagent le même compteur"
ok "limite de débit par jeton, non contournable"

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
