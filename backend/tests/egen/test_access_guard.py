# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Démarrage sécurisé par défaut (T4.2) : chaque combinaison environnement × mode, et CORS."""

from __future__ import annotations

import pytest

from egen.config import ConfigError, check_or_raise
from egen.config.cors import DEVELOPMENT_ORIGINS, cors_origins

OIDC = {"EGEN_OIDC_ISSUER": "https://id.test", "EGEN_OIDC_AUDIENCE": "egen", "EGEN_OIDC_JWKS_URL": "https://id.test/jwks"}


def _env(environment: str, mode: str | None, **extra) -> dict[str, str]:
    env = {
        "EGEN_ROLE": "api", "ENVIRONMENT": environment, "DEBUG": "false", "APP_ENCRYPTION_KEY": "k",
        "DATABASE_URL": "postgresql://u:p@db:5432/x", **extra,
    }
    if mode is not None:
        env["EGEN_AUTH_MODE"] = mode
    return env


@pytest.mark.parametrize("environment", ["development", "staging", "production"])
@pytest.mark.parametrize("mode", [None, "", "none", "tokens", "oidc", "tokens+oidc", "libre"])
def test_environment_by_mode(environment, mode):
    hardened = environment != "development"
    allowed = mode in ("tokens", "oidc", "tokens+oidc") or (not hardened and mode in (None, "", "none"))
    env = _env(environment, mode, **OIDC)
    if allowed:
        report = check_or_raise(env, dotenv_path=None)
        assert any("AUCUNE AUTHENTIFICATION" in w for w in report.warnings) == (mode in (None, "", "none"))
    else:
        with pytest.raises(ConfigError, match="EGEN_AUTH_MODE"):
            check_or_raise(env, dotenv_path=None)


@pytest.mark.parametrize("missing", list(OIDC))
def test_incomplete_oidc_is_refused(missing):
    env = _env("production", "oidc", **{k: v for k, v in OIDC.items() if k != missing})
    with pytest.raises(ConfigError, match=missing):
        check_or_raise(env, dotenv_path=None)


@pytest.mark.parametrize("changes", [{"EGEN_OIDC_JWKS_URL": "http://id.test/jwks"}, {"EGEN_OIDC_ALGORITHMS": "HS256"}])
def test_unsafe_oidc_is_refused(changes):
    with pytest.raises(ConfigError):
        check_or_raise(_env("production", "oidc", **(OIDC | changes)), dotenv_path=None)


@pytest.mark.parametrize("extra", [{}, {"EGEN_STRICT_STARTUP": "false"}])
def test_tolerant_startup_does_not_bypass_the_guard(extra):
    env = {k: v for k, v in _env("production", None, **extra).items() if k != "EGEN_ROLE"}
    with pytest.raises(ConfigError, match="EGEN_AUTH_MODE"):
        check_or_raise(env, dotenv_path=None)


def test_cors_defaults():
    assert cors_origins({}) == list(DEVELOPMENT_ORIGINS)
    assert cors_origins({"ENVIRONMENT": "production"}) == []
    assert cors_origins({"ENVIRONMENT": "production", "EGEN_CORS_ORIGINS": " https://a.test , https://b.test:8443"}) == [
        "https://a.test", "https://b.test:8443"]


@pytest.mark.parametrize("origin", ["*", "https://a.test/chemin", "a.test", "https://*.a.test", "null"])
def test_cors_refuses_unsafe_origins(origin):
    assert cors_origins({"ENVIRONMENT": "production", "EGEN_CORS_ORIGINS": origin}) == []
    with pytest.raises(ConfigError, match="EGEN_CORS_ORIGINS"):
        check_or_raise(_env("production", "tokens", EGEN_CORS_ORIGINS=origin), dotenv_path=None)


def test_application_uses_configured_origins():
    from starlette.middleware.cors import CORSMiddleware

    from main import app

    middleware = next(m for m in app.user_middleware if m.cls is CORSMiddleware)
    assert middleware.kwargs["allow_origins"] == cors_origins()
