# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Secrets : adaptateurs, ``*_FILE``, génération et non-fuite dans les messages (T2.7)."""

from __future__ import annotations

import os
import stat

import pytest

from egen.config import ConfigError, check_or_raise, validate
from egen.secrets import (
    MARKER,
    EnvironmentSecretProvider,
    FileSecretProvider,
    SecretError,
    load_file_secrets,
    resolve_file_secrets,
    secret_names,
)
from egen.secrets.__main__ import main

CANARY = "canari-secret-7f3a9c"


def _file(tmp_path, content: bytes | str, name: str = "secret") -> str:
    path = tmp_path / name
    path.write_bytes(content.encode() if isinstance(content, str) else content)
    return str(path)


def test_providers(tmp_path):
    env = {"OPENAI_API_KEY": "a", "ANTHROPIC_API_KEY_FILE": _file(tmp_path, "b\r\n")}
    assert EnvironmentSecretProvider(env).get("OPENAI_API_KEY") == "a"
    assert EnvironmentSecretProvider(env).get("ANTHROPIC_API_KEY") is None
    assert FileSecretProvider(env).get("ANTHROPIC_API_KEY") == "b"
    assert FileSecretProvider(env).get("OPENAI_API_KEY") is None


def test_secret_names_cover_sensitive_variables_but_not_container_ones():
    names = secret_names()
    assert {"APP_ENCRYPTION_KEY", "DATABASE_URL", "OPENAI_API_KEY"} <= set(names)
    assert "POSTGRES_PASSWORD" not in names


def test_load_fills_environment_and_is_idempotent(tmp_path):
    env = {"APP_ENCRYPTION_KEY_FILE": _file(tmp_path, CANARY + "\n")}
    load_file_secrets(env)
    load_file_secrets(env)  # et dans un sous-processus qui hérite de l'environnement
    assert env["APP_ENCRYPTION_KEY"] == CANARY
    assert env[MARKER] == "APP_ENCRYPTION_KEY"


def test_empty_plain_value_is_not_a_conflict(tmp_path):
    env = {"OPENAI_API_KEY": "", "OPENAI_API_KEY_FILE": _file(tmp_path, "x")}
    load_file_secrets(env)
    assert env["OPENAI_API_KEY"] == "x"


@pytest.mark.parametrize("same_value", [True, False])
def test_plain_and_file_together_are_refused(tmp_path, same_value):
    env = {"OPENAI_API_KEY": CANARY if same_value else "autre", "OPENAI_API_KEY_FILE": _file(tmp_path, CANARY)}
    with pytest.raises(SecretError) as error:
        load_file_secrets(env)
    assert "tous deux définis" in str(error.value) and CANARY not in str(error.value)


@pytest.mark.parametrize(
    ("content", "expected"),
    [
        (b"", "vide"),
        (b"  \n", "vide"),
        (CANARY.encode() + b"\nseconde", "une seule ligne"),
        (CANARY.encode() + b"\0", "une seule ligne"),
        (b"\xff\xfe", "UTF-8"),
        (b"a" * (64 * 1024 + 1), "dépasse"),
    ],
)
def test_bad_file_content(tmp_path, content, expected):
    env = {"OPENAI_API_KEY_FILE": _file(tmp_path, content)}
    with pytest.raises(SecretError) as error:
        load_file_secrets(env)
    assert expected in str(error.value) and CANARY not in str(error.value)
    assert "OPENAI_API_KEY" not in env


def test_bad_paths(tmp_path):
    fifo = tmp_path / "tube"
    os.mkfifo(fifo)
    for path, expected in [
        ("relatif/secret", "absolu"),
        (str(tmp_path / "absent"), "illisible"),
        (str(tmp_path), "OPENAI_API_KEY_FILE"),
        (str(fifo), "ordinaire"),
    ]:
        _, errors = resolve_file_secrets({"OPENAI_API_KEY_FILE": path})
        assert len(errors) == 1 and expected in errors[0]


def test_all_errors_are_reported_together(tmp_path):
    _, errors = resolve_file_secrets({"OPENAI_API_KEY_FILE": "/absent", "APP_ENCRYPTION_KEY_FILE": "/absent"})
    assert len(errors) == 2


def test_strict_production_accepts_file_only_secrets(tmp_path):
    env = {
        "EGEN_ROLE": "api",
        "ENVIRONMENT": "production",
        "DEBUG": "false",
        "EGEN_AUTH_MODE": "tokens",
        "APP_ENCRYPTION_KEY_FILE": _file(tmp_path, CANARY, "key"),
        "DATABASE_URL_FILE": _file(tmp_path, f"postgresql://u:{CANARY}@db:5432/x", "url"),
    }
    assert check_or_raise(env, dotenv_path=None).ok


@pytest.mark.parametrize("mode", [{}, {"EGEN_ROLE": "api"}])
def test_unreadable_secret_blocks_both_modes(mode):
    env = {**mode, "ENVIRONMENT": "development", "APP_ENCRYPTION_KEY_FILE": "/absent"}
    with pytest.raises(ConfigError, match="APP_ENCRYPTION_KEY_FILE"):
        check_or_raise(env, dotenv_path=None)


def test_file_keys_in_dotenv_are_known(tmp_path):
    dotenv = tmp_path / ".env"
    dotenv.write_text(f"ENVIRONMENT=development\nOPENAI_API_KEY_FILE={_file(tmp_path, 'x')}\n")
    assert check_or_raise({"EGEN_ROLE": "api"}, dotenv_path=dotenv).ok


def test_rejected_secret_value_is_never_echoed():
    report = validate({"ENVIRONMENT": "development", "DATABASE_URL": CANARY, "SLACK_WEBHOOK_URL": CANARY}, strict=True)
    assert len(report.errors) == 2 and CANARY not in report.format()
    assert "(masqué)" in report.format()


def test_generate_is_private_silent_and_never_overwrites(tmp_path, capsys):
    target = tmp_path / "secrets"
    args = ["generate", "--dir", str(target), "--db-host", "db"]
    assert main(args) == 0
    values = {p.name: p.read_text() for p in target.iterdir()}
    assert stat.S_IMODE(target.stat().st_mode) == 0o700
    assert all(stat.S_IMODE((target / n).stat().st_mode) == 0o600 for n in values)
    password = values["postgres_password"].strip()
    assert values["database_url"].strip() == f"postgresql://langconfig:{password}@db:5432/langconfig"
    assert values[".gitignore"] == "*\n"
    assert main(args) == 0
    assert {p.name: p.read_text() for p in target.iterdir()} == values
    output = capsys.readouterr().out
    assert password not in output and values["app_encryption_key"].strip() not in output


def test_generate_encodes_an_existing_password(tmp_path):
    (tmp_path / "postgres_password").write_text("a@b:c/d\n")
    assert main(["generate", "--dir", str(tmp_path)]) == 0
    assert "a%40b%3Ac%2Fd@postgres:5432" in (tmp_path / "database_url").read_text()
