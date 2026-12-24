# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Garde de démarrage : refuse de servir sur un schéma qui ne correspond pas au code (T2.8)."""

from __future__ import annotations

import asyncio
import logging

from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from egen.migrate.schema import SchemaState, SchemaStatus, inspect_schema

logger = logging.getLogger("egen.migrate")

REMEDY = "Lancer « python -m egen.bootstrap migrate » (voir docs/egen/operations/migrations.md)."


class SchemaMismatchError(RuntimeError):
    pass


def read_status() -> SchemaStatus:
    from db.database import get_connection_string

    engine = create_engine(get_connection_string(), poolclass=NullPool, connect_args={"connect_timeout": 10})
    try:
        with engine.connect() as connection:
            return inspect_schema(connection)
    finally:
        engine.dispose()


def evaluate(status: SchemaStatus, strict: bool) -> None:
    """Un schéma versionné mais différent du code est toujours refusé. Une base vide ou sans révision n'est refusée
    qu'en démarrage strict : en développement, l'application crée ses tables comme dans LangConfig."""
    if status.state is SchemaState.CURRENT:
        return
    message = f"Schéma de base de données « {status.state.value} » : {status.details}. {REMEDY}"
    if strict or status.state in (SchemaState.OUTDATED, SchemaState.UNKNOWN):
        raise SchemaMismatchError(message)
    logger.warning(message)


async def check_schema(strict: bool) -> None:
    try:
        status = await asyncio.to_thread(read_status)
    except Exception as exc:  # noqa: BLE001
        if strict:
            raise SchemaMismatchError(f"Version du schéma illisible ({type(exc).__name__}) : démarrage refusé.") from None
        logger.warning("Version du schéma non vérifiée (%s).", type(exc).__name__)
        return
    evaluate(status, strict)
