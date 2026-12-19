#!/usr/bin/env bash
# Régénère les fichiers de verrouillage Python (versions exactes + empreintes), identiques sur toutes les plateformes.
#
# Prérequis : `uv` (pip install uv). Aucune installation des paquets n'est faite : seule la résolution est calculée.
# Usage : scripts/egen/lock_python.sh            # régénère
#         scripts/egen/lock_python.sh --upgrade  # autorise la montée de versions (voir docs/egen/operations/mise-a-jour-dependances.md)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
UPGRADE="${1:-}"
COMMON=(--universal --generate-hashes --python-version 3.12 --quiet)
[ "$UPGRADE" = "--upgrade" ] && COMMON+=(--upgrade)

# Les anciens verrouillages servent de préférences : sans --upgrade, les versions déjà verrouillées sont conservées.
uv pip compile backend/requirements.txt     "${COMMON[@]}" --output-file backend/requirements.lock.txt
uv pip compile backend/requirements-dev.txt "${COMMON[@]}" --output-file backend/requirements-dev.lock.txt
echo "Verrouillages écrits : backend/requirements.lock.txt, backend/requirements-dev.lock.txt"
