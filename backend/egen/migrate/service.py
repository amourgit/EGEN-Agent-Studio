# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Service ponctuel ``migrate`` : amène le schéma à la version du code.

* base vide : extensions, création depuis les modèles et marquage de la chaîne amont dans **une** transaction (constat F2 :
  la chaîne amont ne s'applique pas sur une base vide), puis chaîne ``egen`` ;
* base en retard : ``upgrade head`` de la chaîne amont, puis ``egen``, puis création des tables de modèles sans migration
  (ce que l'amont fait au démarrage) ;
* base inconnue ou sans révision : refus, rien n'est modifié.

Un verrou consultatif PostgreSQL empêche deux migrations simultanées.
"""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import time

from alembic import command
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from egen.migrate.schema import BACKEND, EGEN, UPSTREAM, SchemaState, SchemaStatus, inspect_schema

logger = logging.getLogger("egen.migrate")

LOCK_KEY = 0x4547454E  # « EGEN »


class MigrationError(RuntimeError):
    """Migration impossible ; le message dit quoi faire."""


def _wait_for_database(engine: Engine, seconds: float) -> None:
    deadline = time.monotonic() + seconds
    while True:
        try:
            with engine.connect():
                return
        except OperationalError:
            if time.monotonic() >= deadline:
                raise MigrationError("base de données injoignable (vérifier DATABASE_URL).") from None
            time.sleep(1)


def _install(engine: Engine) -> None:
    from db.database import Base

    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        connection.execute(text('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"'))
        Base.metadata.create_all(bind=connection)
        MigrationContext.configure(connection).stamp(UPSTREAM.scripts(), "head")


def _upgrade_upstream() -> None:
    # Processus séparé : `alembic/env.py` (amont) reconfigure la journalisation et lit DATABASE_URL.
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND, check=False)
    if result.returncode != 0:
        raise MigrationError("la chaîne de migrations amont a échoué (voir le journal ci-dessus).")


def _upgrade_egen(engine: Engine) -> None:
    config = EGEN.config()
    with engine.connect() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        connection.commit()


def _setup_checkpoint_tables(database_url: str) -> None:
    """Tables de reprise et de mémoire de LangGraph. Créées ici, par un seul processus : lancés ensemble, les rôles se
    heurteraient en les créant au démarrage. Rejoué à chaque fois (une mise à jour de LangGraph peut en ajouter)."""
    from langgraph.checkpoint.postgres import PostgresSaver
    from langgraph.store.postgres import PostgresStore

    url = os.getenv("ASYNC_DB_URL") or database_url
    url = url.replace("postgresql+asyncpg://", "postgresql://").replace("postgresql+psycopg2://", "postgresql://")
    for factory in (PostgresSaver, PostgresStore):
        with factory.from_conn_string(url) as component:
            component.setup()


def _acquire_lock(connection) -> None:
    # Attente par essais successifs : une requête bloquée garderait un instantané, et `CREATE INDEX CONCURRENTLY`
    # (tables LangGraph) l'attendrait à son tour (interblocage).
    while not connection.execute(text("SELECT pg_try_advisory_lock(:key)"), {"key": LOCK_KEY}).scalar():
        time.sleep(0.5)


def migrate(database_url: str, wait_seconds: float = 0) -> SchemaStatus:
    """Applique ce qui manque et retourne l'état final. Sans effet si le schéma est à jour."""
    from db.database import Base

    engine = create_engine(database_url, poolclass=NullPool)
    try:
        _wait_for_database(engine, wait_seconds)
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as lock:
            _acquire_lock(lock)  # libéré à la fermeture
            with engine.connect() as connection:
                status = inspect_schema(connection)
            logger.info("État du schéma : %s (%s)", status.state.value, status.details)
            if status.state is SchemaState.UNKNOWN:
                raise MigrationError(f"{status.details}. La base est plus récente que ce code : installer la bonne version.")
            if status.state is SchemaState.UNVERSIONED:
                raise MigrationError(f"{status.details}. Voir docs/egen/operations/migrations.md, « Base sans révision ».")
            if status.state is SchemaState.EMPTY:
                _install(engine)
                _upgrade_egen(engine)
            elif status.state is SchemaState.OUTDATED:
                _upgrade_upstream()
                _upgrade_egen(engine)
                Base.metadata.create_all(bind=engine)
            _setup_checkpoint_tables(database_url)
            with engine.connect() as connection:
                status = inspect_schema(connection)
    finally:
        engine.dispose()
    if status.state is not SchemaState.CURRENT:
        raise MigrationError(f"le schéma n'est pas à jour après la migration : {status.details}")
    return status
