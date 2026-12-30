# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Rotation et non-fuite des secrets (T4.9)."""

from __future__ import annotations

import asyncio
import io
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from egen.crypto import keyring, redaction
from services.encryption import EncryptionService

CANARY = "canari-secret-9d81f0c2a7"


def _service(monkeypatch, key: str, salt: bytes | None, old: str = "", environment: str = "development"):
    monkeypatch.setenv("ENVIRONMENT", environment)
    monkeypatch.setenv("APP_ENCRYPTION_KEY", key)
    monkeypatch.setenv("APP_ENCRYPTION_KEYS_OLD", old)
    monkeypatch.setattr(keyring, "installation_salt", lambda: salt)
    service = object.__new__(EncryptionService)
    service._initialize()
    return service


def test_salt_is_per_installation_and_legacy_values_stay_readable(monkeypatch):
    legacy = _service(monkeypatch, "cle-a", None).encrypt(CANARY)
    here = _service(monkeypatch, "cle-a", b"1" * 16)
    assert here.decrypt(legacy) == CANARY
    value = here.encrypt(CANARY)
    assert _service(monkeypatch, "cle-a", b"2" * 16).decrypt(value) == ""  # autre installation : illisible


def test_old_keys_allow_rotation_and_ciphertext_is_never_returned(monkeypatch):
    before = _service(monkeypatch, "cle-a", b"1" * 16).encrypt(CANARY)
    assert _service(monkeypatch, "cle-b", b"1" * 16).decrypt(before) == ""
    assert _service(monkeypatch, "cle-b", b"1" * 16, old="cle-a").decrypt(before) == CANARY
    assert _service(monkeypatch, "cle-b", b"1" * 16).decrypt("ancienne-valeur-en-clair") == "ancienne-valeur-en-clair"


@pytest.mark.parametrize("key", ["", "langconfig-default-insecure-key-change-me"])
def test_default_key_needs_declared_development(monkeypatch, key):
    monkeypatch.setattr(keyring, "installation_salt", lambda: None)
    monkeypatch.setenv("APP_ENCRYPTION_KEY", key)
    monkeypatch.delenv("ENVIRONMENT", raising=False)
    service = object.__new__(EncryptionService)
    service._initialize()
    with pytest.raises(RuntimeError, match="development"):
        service.encrypt("x")
    for environment in ("staging", "production"):
        monkeypatch.setenv("ENVIRONMENT", environment)
        with pytest.raises(RuntimeError):
            object.__new__(EncryptionService)._initialize()


@pytest.fixture
def database():
    base = make_url(os.getenv("TEST_DATABASE_URL", "postgresql://langconfig:langconfig_dev@localhost:5433/langconfig_test"))
    base = base.set(drivername="postgresql")
    admin = create_engine(base, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    name = "egen_rotation_test"
    try:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
            connection.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError:
        pytest.skip("Disposable test PostgreSQL is unavailable")
    url = base.set(database=name).render_as_string(hide_password=False)
    engine = create_engine(url, poolclass=NullPool)
    yield url, engine
    engine.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))


def test_rotation_command_end_to_end(database):
    """Vraie base migrée : enregistrer avec la clé A, tourner vers B, retirer A, tout reste lisible."""
    url, engine = database
    backend = Path(__file__).resolve().parents[2]

    def run(key: str, old: str, *args: str) -> subprocess.CompletedProcess:
        env = {**os.environ, "DATABASE_URL": url, "ENVIRONMENT": "development", "APP_ENCRYPTION_KEY": key,
               "APP_ENCRYPTION_KEYS_OLD": old}
        return subprocess.run([sys.executable, *args], cwd=backend, env=env, capture_output=True, text=True, timeout=180)

    store = ("import config; from db.database import SessionLocal; from models.settings import Settings\n"
             "from services.encryption import encryption_service as e; s = SessionLocal()\n"
             f"s.add(Settings(id=1, api_keys={{'openai': e.encrypt('{CANARY}')}}, local_api_key=e.encrypt('{CANARY}'), "
             f"model_servers=[{{'name': 'm', 'api_key': e.encrypt('{CANARY}')}}])); s.commit()")
    read = ("import config; from db.database import SessionLocal; from models.settings import Settings\n"
            "from services.encryption import encryption_service as e; s = SessionLocal().query(Settings).one()\n"
            f"v = [e.decrypt(s.api_keys['openai']), e.decrypt(s.local_api_key), e.decrypt(s.model_servers[0]['api_key'])]\n"
            f"raise SystemExit(0 if v == ['{CANARY}'] * 3 else 1)")
    assert run("cle-a", "", "-m", "egen.bootstrap", "migrate").returncode == 0
    stored = run("cle-a", "", "-c", store)
    assert stored.returncode == 0, stored.stderr[-600:]
    refused = run("cle-b", "", "-m", "egen.crypto", "rotate")
    assert refused.returncode == 1 and "rien n'a été modifié" in refused.stderr
    assert run("cle-a", "", "-c", read).returncode == 0
    rotated = run("cle-b", "cle-a", "-m", "egen.crypto", "rotate")
    assert rotated.returncode == 0 and "3 valeur(s)" in rotated.stdout, rotated.stderr[-600:]
    assert run("cle-b", "", "-c", read).returncode == 0
    for result in (stored, refused, rotated):
        assert CANARY not in result.stdout + result.stderr


def test_logs_exceptions_and_events_are_masked(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", CANARY)
    redaction.register("secret-dechiffre-42abc")
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger = logging.getLogger("fuite")
    logger.addHandler(handler)
    try:
        logger.error("cle %s et %s", CANARY, "secret-dechiffre-42abc")
        logger.error("url postgresql://u:motdepasse@h/db jeton Bearer abcdefabcdef123456")
        try:
            raise ValueError(CANARY)
        except ValueError:
            logger.exception("échec")
    finally:
        logger.removeHandler(handler)
    written = stream.getvalue()
    for leak in (CANARY, "secret-dechiffre-42abc", "motdepasse", "abcdefabcdef123456"):
        assert leak not in written
    from services.event_bus import EventBus

    async def main():
        bus = EventBus()
        queue = await bus.subscribe("c")
        await bus.publish("c", {"type": "error", "data": {"message": f"refus de {CANARY}", "list": [CANARY]}})
        return await asyncio.wait_for(queue.get(), 2)

    received = asyncio.run(main())
    assert CANARY not in str(received) and redaction.MASK in str(received)


def test_a_prompt_containing_a_platform_secret_is_blocked(monkeypatch):
    monkeypatch.setenv("APP_ENCRYPTION_KEY", CANARY)
    model = FakeListChatModel(responses=["ok", "ok"])
    assert model.invoke("question normale").content == "ok"
    with pytest.raises(redaction.SecretInPrompt):
        model.invoke(f"voici la clé {CANARY}")
    with pytest.raises(redaction.SecretInPrompt):
        asyncio.run(model.ainvoke(f"voici la clé {CANARY}"))
