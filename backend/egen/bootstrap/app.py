# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Application d'un rôle à l'application FastAPI (tâche T2.5)."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from egen.bootstrap.lifespan import build_lifespan
from egen.bootstrap.roles import Role, current_role, spec_for
from egen.config import check_or_raise, effective_env, is_strict, strict_startup_enabled
from egen.migrate.guard import check_schema

logger = logging.getLogger("egen.bootstrap")

# Routes conservées par les rôles sans interface complète : racine et santé. La documentation interactive
# (/docs, /redoc, /openapi.json) est retirée.
HEALTH_PATHS = ("/", "/health")


async def _healthz() -> dict[str, str]:
    """Vie du processus uniquement (l'état des dépendances : `/readyz`, T8.4)."""
    return {"status": "ok"}


def _is_health(path: str) -> bool:
    return path in ("/", "/health", "/healthz") or path.startswith("/health/")


def _guarded(lifespan, strict: bool):
    """Vérifie la version du schéma **avant** tout démarrage (donc avant la création de tables au démarrage)."""

    @asynccontextmanager
    async def wrapper(app):
        await check_schema(strict)
        async with lifespan(app) as state:
            yield state

    return wrapper


def apply_role_to_app(app, role: Role | None = None) -> Role:
    """Adapte l'application au rôle courant. Sans effet pour le rôle ``all`` hors démarrage strict."""
    check_or_raise()  # configuration invalide : lève ConfigError en mode strict, avertit sinon (T2.6)
    role = role or current_role()
    spec = spec_for(role)
    if is_strict() and not any(getattr(r, "path", "") == "/healthz" for r in app.router.routes):
        app.add_api_route("/healthz", _healthz, methods=["GET"], include_in_schema=False)
    env = effective_env()
    strict = strict_startup_enabled(env)
    if role is not Role.ALL or strict:
        app.router.lifespan_context = build_lifespan(role)
    elif not is_strict():  # lancement historique `uvicorn main:app`, sans EGEN_ROLE : rien ne change
        return role
    app.router.lifespan_context = _guarded(app.router.lifespan_context, strict)
    if not spec.full_http:
        before = len(app.router.routes)
        app.router.routes[:] = [r for r in app.router.routes if _is_health(getattr(r, "path", ""))]
        app.openapi_schema = None
        logger.info("Rôle « %s » : %d routes conservées sur %d (santé seulement)", role.value, len(app.router.routes), before)
    return role
