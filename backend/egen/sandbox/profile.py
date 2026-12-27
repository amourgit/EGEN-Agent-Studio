# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Profils ``development`` et ``production`` des outils : ce qui est actif par défaut."""

from __future__ import annotations

import logging
import os

from egen.config.variables import HARDENED_ENVIRONMENTS

logger = logging.getLogger("egen.sandbox")


def hardened() -> bool:
    return os.getenv("ENVIRONMENT", "development").strip().lower() in HARDENED_ENVIRONMENTS


def risky_enabled(name: str) -> bool:
    """``mcp``, ``codex`` : actifs en développement ; ailleurs seulement si listés dans ``EGEN_RISKY_TOOLS``."""
    listed = {v.strip().lower() for v in os.getenv("EGEN_RISKY_TOOLS", "").split(",") if v.strip()}
    if not hardened():
        return True
    if name in listed:
        logger.warning("Outil à risque « %s » activé explicitement (EGEN_RISKY_TOOLS).", name)
        return True
    return False
