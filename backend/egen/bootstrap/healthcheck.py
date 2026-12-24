# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Sonde de conteneur : ``python -m egen.bootstrap.healthcheck``. Le port suit le rôle du processus principal."""

from __future__ import annotations

import os
import sys
import urllib.request
from pathlib import Path

from egen.bootstrap.roles import ROLE_SPECS, Role


def port_from_command(argv: list[str], environ: dict[str, str]) -> int:
    """``PORT`` ou ``--port`` s'ils sont donnés, sinon le port par défaut du rôle lancé."""
    if "--port" in argv[:-1]:
        return int(argv[argv.index("--port") + 1])
    if environ.get("PORT"):
        return int(environ["PORT"])
    role = next((Role(a) for a in argv if a in {r.value for r in Role}), Role.ALL)
    return ROLE_SPECS[role].default_port


def main() -> int:
    try:
        command = Path("/proc/1/cmdline").read_bytes().decode().split("\0")
        port = port_from_command([a for a in command if a], dict(os.environ))
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=4) as response:
            return 0 if response.status == 200 else 1
    except (OSError, ValueError):
        return 1


if __name__ == "__main__":
    sys.exit(main())
