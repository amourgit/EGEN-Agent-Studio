#!/usr/bin/env bash
# Démarre un faux fournisseur de modèle et l'API, exécute la commande donnée, puis arrête les deux.
#
# Prérequis : environnement Python du backend activé, base PostgreSQL initialisée (voir docs/egen/rapports/baseline.md),
# variable DATABASE_URL définie. Si `sentence-transformers` n'est pas installé, la cale de test d'embeddings est
# ajoutée automatiquement au chemin Python (réservé aux tests).
#
# Exemple : scripts/egen/baseline/run_stack.sh python scripts/egen/baseline/smoke_baseline.py
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
HERE="$ROOT/scripts/egen/baseline"
: "${DATABASE_URL:?DATABASE_URL doit être défini}"

export ENVIRONMENT="${ENVIRONMENT:-development}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-fake-key}"
export OPENAI_BASE_URL="http://127.0.0.1:8766/v1"
export APP_ENCRYPTION_KEY="${APP_ENCRYPTION_KEY:-$(python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')}"
if ! python -c "import sentence_transformers" 2>/dev/null; then
  export PYTHONPATH="$HERE/shim${PYTHONPATH:+:$PYTHONPATH}"
  echo "Avertissement : sentence-transformers absent, cale d'embeddings factice activée (test uniquement)." >&2
fi

cleanup() { kill "${FAKE_PID:-}" "${API_PID:-}" 2>/dev/null || true; }
trap cleanup EXIT

uvicorn --app-dir "$HERE" fake_openai:app --port 8766 --log-level warning &
FAKE_PID=$!
(cd "$ROOT/backend" && uvicorn main:app --host 127.0.0.1 --port 8765 --log-level warning) &
API_PID=$!

for _ in $(seq 1 90); do
  curl -sf http://127.0.0.1:8765/ >/dev/null && break
  sleep 1
done
curl -sf http://127.0.0.1:8765/ >/dev/null || { echo "L'API n'a pas démarré." >&2; exit 2; }

"$@"
