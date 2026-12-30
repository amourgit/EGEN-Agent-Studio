# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Migrations en production et garde de démarrage (T2.8). Les tests de base exigent un PostgreSQL jetable."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from egen.migrate import SchemaState, SchemaStatus, inspect_schema
from egen.migrate.guard import SchemaMismatchError, evaluate
from egen.migrate.schema import EGEN, UPSTREAM

BACKEND = Path(__file__).resolve().parents[2]
NAME = "egen_migrate_test"


@pytest.mark.parametrize("strict", [True, False])
@pytest.mark.parametrize("state", list(SchemaState))
def test_guard_decision(state, strict):
    refused = state in (SchemaState.OUTDATED, SchemaState.UNKNOWN) or (strict and state is not SchemaState.CURRENT)
    if refused:
        with pytest.raises(SchemaMismatchError, match="migrate"):
            evaluate(SchemaStatus(state, "x"), strict)
    else:
        evaluate(SchemaStatus(state, "x"), strict)


def test_each_chain_has_exactly_one_head():
    assert len(UPSTREAM.scripts().get_heads()) == 1
    assert len(EGEN.scripts().get_heads()) == 1


@pytest.fixture
def database():
    """Base jetable créée pour chaque test, à côté de ``TEST_DATABASE_URL``."""
    base = make_url(os.getenv("TEST_DATABASE_URL", "postgresql://langconfig:langconfig_dev@localhost:5433/langconfig_test"))
    base = base.set(drivername="postgresql")
    admin = create_engine(base, isolation_level="AUTOCOMMIT", poolclass=NullPool)

    def drop():
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {NAME} WITH (FORCE)"))

    try:
        drop()
        with admin.connect() as connection:
            connection.execute(text(f"CREATE DATABASE {NAME}"))
    except OperationalError:
        pytest.skip("Disposable test PostgreSQL is unavailable")
    url = base.set(database=NAME).render_as_string(hide_password=False)
    engine = create_engine(url, poolclass=NullPool)
    yield url, engine
    engine.dispose()
    drop()


def _run(url: str, *args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "DATABASE_URL": url, "ENVIRONMENT": "development"}
    env.pop("DATABASE_URL_FILE", None)
    return subprocess.run([sys.executable, "-m", *args], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=180)


def _migrate(url: str, *args: str) -> subprocess.CompletedProcess:
    return _run(url, "egen.bootstrap", "migrate", *args)


def _state(engine) -> SchemaState:
    with engine.connect() as connection:
        return inspect_schema(connection).state


def test_fresh_install_then_idempotent(database):
    url, engine = database
    assert _state(engine) is SchemaState.EMPTY
    assert _migrate(url, "--check").returncode == 1
    assert _state(engine) is SchemaState.EMPTY  # --check ne modifie rien
    for _ in range(2):
        result = _migrate(url)
        assert result.returncode == 0, result.stderr
    assert _state(engine) is SchemaState.CURRENT
    assert _migrate(url, "--check").returncode == 0


def test_upgrade_from_older_schema(database):
    url, engine = database
    assert _migrate(url).returncode == 0
    downgrade = _run(url, "alembic", "downgrade", "-1")
    assert downgrade.returncode == 0, downgrade.stderr
    assert _state(engine) is SchemaState.OUTDATED
    result = _migrate(url)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _state(engine) is SchemaState.CURRENT


def test_upstream_installation_is_adopted_without_data_loss(database):
    """Base installée par LangConfig au commit de base : chaîne amont à jour, pas encore de chaîne ``egen``."""
    url, engine = database
    assert _migrate(url).returncode == 0
    with engine.begin() as connection:
        connection.execute(text("DROP TABLE alembic_version_egen, egen_api_tokens, egen_audit_log, egen_connectors, egen_approvals, egen_installation, egen_webhook_seen"))
        connection.execute(text("INSERT INTO projects (name) VALUES ('conservé')"))
    assert _state(engine) is SchemaState.OUTDATED
    result = _migrate(url)
    assert result.returncode == 0, result.stdout + result.stderr
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM projects")).scalar() == 1


@pytest.mark.parametrize(
    ("sql", "expected"),
    [
        ("UPDATE alembic_version SET version_num = '999_futur'", SchemaState.UNKNOWN),
        ("DROP TABLE alembic_version", SchemaState.UNVERSIONED),
    ],
)
def test_refuses_what_it_cannot_migrate_and_changes_nothing(database, sql, expected):
    url, engine = database
    assert _migrate(url).returncode == 0
    with engine.begin() as connection:
        connection.execute(text(sql))
    tables = set(inspect(engine).get_table_names())
    result = _migrate(url)
    assert result.returncode == 2 and "Erreur" in result.stderr
    assert _state(engine) is expected
    assert set(inspect(engine).get_table_names()) == tables


def test_concurrent_migrations(database):
    url, engine = database
    env = {**os.environ, "DATABASE_URL": url, "ENVIRONMENT": "development"}
    processes = [
        subprocess.Popen([sys.executable, "-m", "egen.bootstrap", "migrate"], cwd=BACKEND, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(3)
    ]
    assert [p.wait(timeout=180) for p in processes] == [0, 0, 0]
    assert _state(engine) is SchemaState.CURRENT


def test_roles_can_start_together_after_migrate(database):
    """La création simultanée des tables LangGraph faisait échouer un rôle : `migrate` les crée désormais seul."""
    url, engine = database
    assert _migrate(url).returncode == 0
    tables = set(inspect(engine).get_table_names())
    assert {"checkpoints", "checkpoint_migrations", "store", "store_migrations"} <= tables
    code = ("import asyncio; import config\n"
            "from core.workflows.checkpointing.manager import setup_checkpointing\n"
            "asyncio.run(setup_checkpointing())")
    env = {**os.environ, "DATABASE_URL": url, "ENVIRONMENT": "development"}
    processes = [subprocess.Popen([sys.executable, "-c", code], cwd=BACKEND, env=env,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(4)]
    outputs = [(p.communicate(timeout=180)[0], p.returncode) for p in processes]
    assert [code for _, code in outputs] == [0, 0, 0, 0], outputs[0][0][-800:]
    assert not any("Store initialization failed" in output for output, _ in outputs)


def test_unreachable_database_fails_without_leaking_the_password():
    result = _migrate("postgresql://u:canari-mdp@127.0.0.1:1/x", "--wait", "1")
    assert result.returncode == 2
    assert "canari-mdp" not in result.stdout + result.stderr


def test_token_commands_after_migration(database):
    """T4.1 : de la base vide au jeton utilisable, puis révoqué ; le jeton n'est écrit qu'une fois."""
    url, engine = database
    assert _migrate(url).returncode == 0
    created = _run(url, "egen.identity", "create", "--name", "ci", "--scopes", "admin")
    assert created.returncode == 0, created.stderr
    token = created.stdout.strip()
    assert token.startswith("egen_") and token not in created.stderr
    listed = _run(url, "egen.identity", "list").stdout
    assert "ci" in listed and token not in listed
    identifier = listed.split()[0]
    with engine.connect() as connection:
        assert token not in str(connection.execute(text("SELECT * FROM egen_api_tokens")).fetchall())
    assert _run(url, "egen.identity", "revoke", identifier).returncode == 0
    assert "révoqué" in _run(url, "egen.identity", "list").stdout


def test_audit_log_is_written(database, monkeypatch):
    url, engine = database
    assert _migrate(url).returncode == 0
    import db.database
    from egen.authorization import audit
    from egen.authorization.policy import Decision
    from egen.identity.ports import Principal

    monkeypatch.setattr(db.database, "engine", engine)
    audit.record(Principal("service:t", "service", frozenset(), "id"), "POST /api/x", Decision(False, "write", "portee_manquante"))
    with engine.connect() as connection:
        row = connection.execute(text("SELECT subject, action, required, allowed, reason FROM egen_audit_log")).one()
    assert tuple(row) == ("service:t", "POST /api/x", "write", False, "portee_manquante")
