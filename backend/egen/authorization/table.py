# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Génère la table des portées par route : ``python -m egen.authorization.table`` (depuis ``backend/``)."""

from __future__ import annotations

from pathlib import Path

from egen.authorization.policy import required_scope
from egen.identity.http import is_public

TARGET = Path(__file__).resolve().parents[3] / "docs/egen/operations/portees.md"


def render(app) -> str:
    rows = sorted({
        (route.path, method) for route in app.routes if getattr(route, "methods", None)
        for method in route.methods - {"HEAD", "OPTIONS"}
    })
    lines = [
        "# Portées par route (T4.4)", "",
        "Généré par `python -m egen.authorization.table` : ne pas modifier à la main. `admin` vaut toutes les portées.",
        "", "| Route | Méthode | Portée exigée |", "|---|---|---|",
    ]
    for path, method in rows:
        public = is_public(method, path.replace("{trigger_id}", "1"))
        lines.append(f"| `{path}` | {method} | {'publique' if public else f'`{required_scope(method, path)}`'} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    from main import app

    TARGET.write_text(render(app), encoding="utf-8")
    print(f"Écrit : {TARGET}")
