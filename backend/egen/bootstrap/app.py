# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Application d'un rôle à l'application FastAPI (tâche T2.5)."""

from __future__ import annotations

import logging

from egen.bootstrap.lifespan import build_lifespan
from egen.bootstrap.roles import Role, current_role, spec_for
from egen.config import check_or_raise, effective_env, strict_startup_enabled

logger = logging.getLogger("egen.bootstrap")

# Routes conservées par les rôles sans interface complète : racine et santé. La documentation interactive
# (/docs, /redoc, /openapi.json) est retirée.
HEALTH_PATHS = ("/", "/health")


def _is_health(path: str) -> bool:
    return path == "/" or path == "/health" or path.startswith("/health/")


def apply_role_to_app(app, role: Role | None = None) -> Role:
    """Adapte l'application au rôle courant. Sans effet pour le rôle ``all`` hors démarrage strict."""
    check_or_raise()  # configuration invalide : lève ConfigError en mode strict, avertit sinon (T2.6)
    role = role or current_role()
    spec = spec_for(role)
    if role is Role.ALL and not strict_startup_enabled(effective_env()):
        return role
    app.router.lifespan_context = build_lifespan(role)
    if not spec.full_http:
        before = len(app.router.routes)
        app.router.routes[:] = [r for r in app.router.routes if _is_health(getattr(r, "path", ""))]
        app.openapi_schema = None
        logger.info("Rôle « %s » : %d routes conservées sur %d (santé seulement)", role.value, len(app.router.routes), before)
    return role
