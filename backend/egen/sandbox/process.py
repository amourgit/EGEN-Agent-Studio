# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Sous-processus (serveurs MCP) : commandes admises, environnement purgé, limites de ressources."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from pathlib import Path

# Seules ces variables de la plateforme sont transmises : ni secrets, ni configuration.
INHERITED = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR", "TERM", "NODE_PATH", "npm_config_cache", "SYSTEMROOT", "APPDATA")
DEFAULT_COMMANDS = "npx,node,uvx,python,python3"


def clean_env(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    env = {k: os.environ[k] for k in INHERITED if k in os.environ}
    env.update(extra or {})
    return env


def check_command(command: Sequence[str]) -> None:
    allowed = {c.strip() for c in (os.getenv("EGEN_MCP_ALLOWED_COMMANDS", "").strip() or DEFAULT_COMMANDS).split(",")}
    if not command or Path(command[0]).name not in allowed:
        raise PermissionError(f"Command not allowed: {command[0] if command else '(empty)'}")


def limit_resources() -> None:
    """Exécuté dans le processus fils (POSIX) : pas de vidage mémoire, descripteurs et taille de fichier bornés."""
    import resource

    for kind, value in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_NOFILE, 1024), (resource.RLIMIT_FSIZE, 1024**3)):
        _, hard = resource.getrlimit(kind)
        limit = value if hard == resource.RLIM_INFINITY else min(value, hard)
        resource.setrlimit(kind, (limit, limit))
