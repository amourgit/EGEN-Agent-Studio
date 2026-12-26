# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Origines web autorisées à appeler l'API depuis un navigateur (CORS), T4.2."""

from __future__ import annotations

import os
import re
from collections.abc import Mapping

# Outils de développement de l'amont : admis par défaut en développement seulement.
DEVELOPMENT_ORIGINS = (
    "tauri://localhost", "http://tauri.localhost", "http://localhost:1425", "http://127.0.0.1:1425",
    "http://localhost:5173", "http://127.0.0.1:5173",
)
ORIGIN = re.compile(r"^(https?|tauri)://([A-Za-z0-9._-]+|\[[0-9A-Fa-f:]+\])(:[0-9]{1,5})?$")


def parse_origins(raw: str) -> tuple[list[str], list[str]]:
    """``(valides, refusées)``. « * » est toujours refusé : l'API accepte les identifiants du navigateur."""
    values = [v.strip() for v in raw.split(",") if v.strip()]
    valid = [v for v in values if ORIGIN.match(v)]
    return valid, [v for v in values if not ORIGIN.match(v)]


def cors_origins(env: Mapping[str, str] | None = None) -> list[str]:
    env = os.environ if env is None else env
    raw = env.get("EGEN_CORS_ORIGINS", "").strip()
    if raw:
        return parse_origins(raw)[0]
    development = env.get("ENVIRONMENT", "development").strip().lower() in ("", "development")
    return list(DEVELOPMENT_ORIGINS) if development else []
