#!/usr/bin/env bash
# Vérifie que les verrouillages Python correspondent aux fichiers d'exigences (sans monter aucune version).
#
# Principe : on recalcule la résolution en réutilisant le verrouillage existant comme préférence. Si les exigences
# ont changé sans régénérer le verrouillage, le résultat diffère et le contrôle échoue.
# Prérequis : `uv`. Code de sortie : 0 synchronisé, 1 désynchronisé.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
status=0
for name in requirements requirements-dev; do
  cp "backend/$name.lock.txt" "$TMP/$name.lock.txt"
  uv pip compile "backend/$name.txt" --universal --generate-hashes --python-version 3.12 --quiet \
    --output-file "$TMP/$name.lock.txt"
  # La ligne d'en-tête qui rappelle la commande contient le chemin de sortie : on l'ignore.
  strip() { grep -v '^#    uv pip compile' "$1"; }
  if diff -q <(strip "backend/$name.lock.txt") <(strip "$TMP/$name.lock.txt") >/dev/null; then
    echo "OK : backend/$name.lock.txt est synchronisé avec backend/$name.txt"
  else
    echo "ERREUR : backend/$name.lock.txt n'est pas synchronisé avec backend/$name.txt. Lancer scripts/egen/lock_python.sh"
    diff <(strip "backend/$name.lock.txt") <(strip "$TMP/$name.lock.txt") | head -10 || true
    status=1
  fi
done
exit $status
