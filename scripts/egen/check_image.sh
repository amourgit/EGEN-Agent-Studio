#!/usr/bin/env bash
# Vérification de l'image backend (T2.2), et des secrets (T2.7) et migrations (T2.8) sur l'image réelle.
# Tout tourne sur un réseau Docker **sans accès Internet**. Prérequis : Docker ; image déjà construite.
# Usage : scripts/egen/check_image.sh <image>
set -euo pipefail
IMAGE="$1"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
NET=egen-image-check
WORK="$(mktemp -d)"
ROLES="all api worker scheduler"

fail() { echo "::error title=check_image::$1"; echo "ÉCHEC $1"; exit 1; }
ok() { echo "OK     $1"; }
cleanup() {
  docker rm -f -v egen-db $(for r in $ROLES; do echo "egen-$r"; done) >/dev/null 2>&1 || true
  docker network rm "$NET" >/dev/null 2>&1 || true
}
trap cleanup EXIT
cleanup

docker network create --internal "$NET" >/dev/null
chmod 755 "$WORK" && mkdir "$WORK/secrets" && chmod 777 "$WORK/secrets"
docker run --rm --network none -v "$WORK/secrets:/out" --entrypoint python "$IMAGE" \
  -m egen.secrets generate --dir /out --db-host egen-db >/dev/null || fail "génération des secrets"
docker run -d --name egen-db --network "$NET" -v "$WORK/secrets/postgres_password:/run/secrets/pw:ro" \
  -e POSTGRES_USER=langconfig -e POSTGRES_DB=langconfig -e POSTGRES_PASSWORD_FILE=/run/secrets/pw \
  pgvector/pgvector:pg16 >/dev/null

RUN_ARGS=(--read-only --network "$NET"
  -v "$WORK/secrets/database_url:/run/secrets/database_url:ro"
  -v "$WORK/secrets/app_encryption_key:/run/secrets/app_encryption_key:ro"
  -e ENVIRONMENT=production -e DEBUG=false -e EGEN_AUTH_MODE=tokens
  -e DATABASE_URL_FILE=/run/secrets/database_url
  -e APP_ENCRYPTION_KEY_FILE=/run/secrets/app_encryption_key)

[ "$(docker run --rm --entrypoint id "$IMAGE" -u)" != "0" ] || fail "l'image s'exécute en root"
ok "utilisateur non-root"
docker run --rm --entrypoint python "$IMAGE" -c "
import importlib.util as u, sys
sys.exit(1 if any(u.find_spec(m) for m in ('pytest', 'ruff', 'pip')) else 0)" || fail "outils de développement présents"
docker run --rm --entrypoint sh "$IMAGE" -c '! test -e /app/.env && ! test -e /app/backend/tests' || fail ".env ou tests dans l'image"
ok "ni outils de développement, ni tests, ni .env"

docker run --rm "${RUN_ARGS[@]}" "$IMAGE" migrate --wait 120 >"$WORK/migrate.log" 2>&1 \
  || fail "migrate : $(tail -5 "$WORK/migrate.log" | tr '\n' ' ')"
ok "migrate (lecture seule, sans Internet)"

for role in $ROLES; do
  docker run -d --name "egen-$role" "${RUN_ARGS[@]}" "$IMAGE" "$role" >/dev/null
  state=starting
  for _ in $(seq 1 60); do
    state="$(docker inspect -f '{{if .State.Running}}{{.State.Health.Status}}{{else}}exited{{end}}' "egen-$role")"
    [ "$state" = healthy ] || [ "$state" = exited ] && break
    sleep 3
  done
  docker logs "egen-$role" >"$WORK/$role.log" 2>&1
  [ "$state" = healthy ] || fail "$role $state : $(grep -iE 'error|read-only|permission' "$WORK/$role.log" | tail -5 | tr '\n' ' ')"
  ! grep -qiE 'read-only file system|permission denied' "$WORK/$role.log" || fail "$role : écriture hors volume : $(grep -iE 'read-only|permission' "$WORK/$role.log" | head -3 | tr '\n' ' ')"
  for name in database_url app_encryption_key postgres_password; do
    value="$(sudo -n cat "$WORK/secrets/$name" 2>/dev/null || cat "$WORK/secrets/$name")"
    ! { docker inspect "egen-$role"; cat "$WORK/$role.log"; } | grep -qF -- "$value" || fail "$role : secret $name visible"
  done
  ok "$role : /healthz répond, lecture seule, aucun secret dans inspect ni logs"
  [ "$role" = all ] || docker rm -f -v "egen-$role" >/dev/null
done

docker exec -i egen-all python - "$(cat "$ROOT/backend/tests/fixtures/minilm_embedding_baseline.json")" <<'PY' || fail "modèle d'embeddings embarqué"
import json, sys
import numpy as np
from sentence_transformers import SentenceTransformer
fixture = json.loads(sys.argv[1])
model = SentenceTransformer(fixture["model"], device="cpu")
actual = model.encode(fixture["texts"], normalize_embeddings=True, show_progress_bar=False)
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
adapter = HuggingFaceEmbedding(model_name=fixture["model"], device="cpu", normalize=True)  # chemin de l'application
np.testing.assert_allclose(np.asarray(adapter.get_text_embedding_batch(fixture["texts"])),
                           np.asarray(fixture["vectors"]), rtol=0, atol=fixture["absolute_tolerance"])
np.testing.assert_allclose(actual, np.asarray(fixture["vectors"]), rtol=0, atol=fixture["absolute_tolerance"])
PY
ok "modèle d'embeddings embarqué, vecteurs identiques à la référence, hors ligne"
