# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Confinement des outils de lecture de fichiers à l'espace de travail."""

from __future__ import annotations

import os
from pathlib import Path

from egen.sandbox.profile import hardened

WORKSPACE = Path(__file__).resolve().parents[2] / "outputs"


def confinement_active() -> bool:
    """``EGEN_TOOLS_CONFINE`` ; sans valeur : actif hors développement ou dès que l'authentification est activée."""
    value = os.getenv("EGEN_TOOLS_CONFINE", "").strip().lower()
    if value:
        return value not in ("false", "0", "no", "off")
    return hardened() or os.getenv("EGEN_AUTH_MODE", "").strip() not in ("", "none")


def roots() -> list[Path]:
    extra = [Path(p.strip()).resolve() for p in os.getenv("EGEN_TOOLS_ALLOWED_PATHS", "").split(",")
             if p.strip() and os.path.isabs(p.strip())]
    return [WORKSPACE.resolve(), *extra]


def allowed(path: Path) -> bool:
    """Sur le chemin **réel** (liens symboliques et ``..`` résolus)."""
    if not confinement_active():
        return True
    real = path.resolve()
    return any(real == root or real.is_relative_to(root) for root in roots())


def confine(path: str) -> Path:
    if "\0" in path:
        raise PermissionError("Access denied: invalid path")
    candidate = Path(path)
    if confinement_active() and not candidate.is_absolute():
        candidate = WORKSPACE / candidate
    real = candidate.resolve()
    if not allowed(real):
        raise PermissionError("Access denied: path is outside the workspace")
    return real
