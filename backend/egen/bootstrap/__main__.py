# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Lancement d'un rôle : ``python -m egen.bootstrap <rôle> [--host H] [--port P] [--reload]`` (depuis ``backend/``).

Les rôles ``worker`` et ``scheduler`` ouvrent un port de santé uniquement ; ``api`` et ``all`` exposent l'API complète.
"""

from __future__ import annotations

import argparse
import os
import sys

from egen.bootstrap.roles import ROLE_ENV_VAR, ROLE_SPECS, Role, parse_role
from egen.config import ConfigError, check_or_raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m egen.bootstrap", description=__doc__)
    parser.add_argument("role", help="rôle : " + ", ".join(r.value for r in Role))
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=None, help="port (défaut selon le rôle : api et all 8780, worker 8781, scheduler 8782)")
    parser.add_argument("--reload", action="store_true", help="rechargement automatique (développement)")
    args = parser.parse_args(argv)

    try:
        role = parse_role(args.role)
    except ValueError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    spec = ROLE_SPECS[role]
    if not spec.implemented:
        task = {"delivery": "T5.7", "migrate": "T2.8"}[role.value]
        print(f"Erreur : le rôle « {role.value} » n'est pas encore implémenté (tâche {task} du plan).", file=sys.stderr)
        return 2

    os.environ[ROLE_ENV_VAR] = role.value
    try:
        check_or_raise()
    except ConfigError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        print("Voir docs/egen/operations/variables.md.", file=sys.stderr)
        return 2
    import uvicorn

    uvicorn.run("main:app", host=args.host, port=args.port or int(os.environ.get("PORT", spec.default_port)), reload=args.reload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
