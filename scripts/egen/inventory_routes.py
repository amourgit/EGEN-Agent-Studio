#!/usr/bin/env python3
# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Inventaire de toutes les routes de l'API backend (tâche T1.1, réutilisé par T4.3).

Importe l'application FastAPI (sans la démarrer) et écrit un CSV : méthode, chemin, module, fonction, étiquettes,
authentification requise, indicateur d'écriture, indicateur de sensibilité (heuristique), présence du chemin entre guillemets dans `src/` (indicatif ; la colonne
`zones_interface`, ajoutée par inventory_frontend.py, rattache les appels réels aux zones de l'interface).

Prérequis : environnement Python du backend activé ; DATABASE_URL défini ; si `sentence-transformers` est absent,
ajouter `scripts/egen/baseline/shim` au PYTHONPATH (voir docs/egen/rapports/baseline.md).

Usage :
    python scripts/egen/inventory_routes.py --output docs/egen/audit/routes.csv
    python scripts/egen/inventory_routes.py --check-public /healthz /readyz   # échoue si une route non listée est publique
"""

from __future__ import annotations

import argparse
import csv
import inspect
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SENSITIVE_WORDS = (
    "settings", "api-key", "api_key", "secret", "token", "oauth", "mcp", "cli", "exec", "shell", "file", "upload",
    "webhook", "hermes", "codex", "memory", "delete", "export", "import", "tools", "skills", "schedule", "trigger",
)
AUTH_HINTS = ("auth", "current_user", "bearer", "api_key_header", "oauth2", "security")


def load_app():
    sys.path.insert(0, str(ROOT / "backend"))
    os.chdir(ROOT / "backend")
    from main import app  # noqa: PLC0415

    return app


def requires_auth(route) -> bool:
    """Vrai si une dépendance de la route ressemble à une authentification (aucune n'existe à la base amont)."""
    dependant = getattr(route, "dependant", None)
    stack = list(getattr(dependant, "dependencies", []) or [])
    while stack:
        dep = stack.pop()
        name = getattr(getattr(dep, "call", None), "__name__", "") or ""
        if any(hint in name.lower() for hint in AUTH_HINTS):
            return True
        stack.extend(getattr(dep, "dependencies", []) or [])
    return False


def ui_pattern(path: str) -> re.Pattern[str]:
    parts = re.split(r"\{[^}]+\}", path)
    body = r"(?:\$\{[^}]*\}|[^/'\"`\s?]+)".join(re.escape(part) for part in parts)
    return re.compile(r"""['"`]""" + body)


def load_ui_text() -> str:
    chunks = []
    for ext in ("*.ts", "*.tsx"):
        for file in (ROOT / "src").rglob(ext):
            if "/egen/" not in file.as_posix():
                chunks.append(file.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(chunks)


def collect(app) -> list[dict]:
    ui_text = load_ui_text()
    rows = []
    for route in app.routes:
        methods = sorted(m for m in (getattr(route, "methods", None) or []) if m not in {"HEAD", "OPTIONS"})
        if not methods or not hasattr(route, "endpoint"):
            continue
        endpoint = route.endpoint
        path = route.path
        pattern = ui_pattern(path)
        alt = ui_pattern(path[4:]) if path.startswith("/api/") else None
        used = bool(pattern.search(ui_text) or (alt and alt.search(ui_text)))
        for method in methods:
            lowered = path.lower()
            rows.append(
                {
                    "methode": method,
                    "chemin": path,
                    "module": getattr(inspect.getmodule(endpoint), "__name__", "?"),
                    "fonction": getattr(endpoint, "__name__", "?"),
                    "etiquettes": "|".join(getattr(route, "tags", []) or []),
                    "authentification": "oui" if requires_auth(route) else "non",
                    "ecriture": "oui" if method in WRITE_METHODS else "non",
                    "sensible": "oui" if any(word in lowered for word in SENSITIVE_WORDS) else "non",
                    "litteral_dans_src": "oui" if used else "non",
                }
            )
    rows.sort(key=lambda r: (r["chemin"], r["methode"]))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, help="fichier CSV à écrire")
    parser.add_argument("--check-public", nargs="*", help="chemins autorisés sans authentification ; échoue sinon")
    args = parser.parse_args()
    if args.output:
        args.output = args.output.resolve()  # avant que load_app() ne change de dossier courant

    rows = collect(load_app())
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
    print(f"{len(rows)} couples (méthode, chemin) sur {len({r['chemin'] for r in rows})} chemins.")

    if args.check_public is not None:
        allowed = set(args.check_public)
        exposed = [r for r in rows if r["authentification"] == "non" and r["chemin"] not in allowed]
        for r in exposed[:20]:
            print(f"PUBLIC : {r['methode']} {r['chemin']}")
        if exposed:
            print(f"ERREUR : {len(exposed)} routes sans authentification hors liste autorisée.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
