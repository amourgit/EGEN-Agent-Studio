# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Identité (T4.1). Les tests des jetons de service exigent un PostgreSQL jetable (``TEST_DATABASE_URL``)."""

from __future__ import annotations

import logging
import os
import time
from datetime import timedelta
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import create_engine, text, update
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from egen.identity import DevelopmentIdentity, IdentityError, OidcIdentity, ServiceTokens, build_identity
from egen.identity.tokens import _now, api_tokens, metadata

ISSUER, AUDIENCE, JWKS = "https://id.exemple.test", "egen", "https://id.exemple.test/jwks"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _oidc() -> OidcIdentity:
    keys = SimpleNamespace(get_signing_key_from_jwt=lambda token: SimpleNamespace(key=KEY.public_key()))
    return OidcIdentity(ISSUER, AUDIENCE, JWKS, keys=keys)


def _jwt(key=KEY, algorithm="RS256", **changes) -> str:
    claims = {"iss": ISSUER, "aud": AUDIENCE, "sub": "amina", "exp": int(time.time()) + 300, "scope": "admin runs:read"}
    claims.update(changes)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, algorithm=algorithm)


def _refused(adapter, token, reason):
    with pytest.raises(IdentityError) as error:
        adapter.authenticate(token)
    assert error.value.reason == reason


def test_oidc_valid():
    principal = _oidc().authenticate(_jwt())
    assert (principal.subject, principal.kind) == ("user:amina", "user")
    assert principal.scopes == {"admin", "runs:read"}


@pytest.mark.parametrize(
    ("token", "reason"),
    [
        (lambda: _jwt(exp=int(time.time()) - 600), "jeton_expire"),
        (lambda: _jwt(aud="autre"), "mauvaise_audience"),
        (lambda: _jwt(iss="https://pirate.test"), "mauvais_emetteur"),
        (lambda: _jwt(key=OTHER), "signature_invalide"),
        (lambda: _jwt(key="x" * 32, algorithm="HS256"), "algorithme_interdit"),
        (lambda: jwt.encode({"sub": "a"}, None, algorithm="none"), "algorithme_interdit"),
        (lambda: _jwt(algorithm="RS512"), "algorithme_interdit"),
        (lambda: _jwt(exp=None), "jeton_invalide"),
        (lambda: _jwt(sub=None), "jeton_invalide"),
        (lambda: "pas-un-jeton", "jeton_invalide"),
        (lambda: None, "jeton_absent_ou_mal_forme"),
    ],
)
def test_oidc_refusals(token, reason):
    _refused(_oidc(), token(), reason)


def test_oidc_unreachable_keys_refuses_access():
    adapter = OidcIdentity(ISSUER, AUDIENCE, "http://127.0.0.1:1/jwks")
    _refused(adapter, _jwt(), "cle_de_signature_introuvable")


@pytest.mark.parametrize("algorithms", [("none",), ("HS256",), ()])
def test_oidc_refuses_dangerous_configuration(algorithms):
    with pytest.raises(ValueError):
        OidcIdentity(ISSUER, AUDIENCE, JWKS, algorithms)


@pytest.mark.parametrize(
    "env",
    [{}, {"EGEN_AUTH_MODE": "libre"}, {"EGEN_AUTH_MODE": "none"}, {"EGEN_AUTH_MODE": "none", "ENVIRONMENT": "production"},
     {"EGEN_AUTH_MODE": "oidc"}],
)
def test_factory_refuses(env):
    with pytest.raises(ValueError):
        build_identity(env, engine=None)


def test_factory_development():
    adapter = build_identity({"EGEN_AUTH_MODE": "none", "ENVIRONMENT": "development"}, engine=None)
    assert isinstance(adapter, DevelopmentIdentity)


@pytest.fixture
def engine():
    url = make_url(os.getenv("TEST_DATABASE_URL", "postgresql://langconfig:langconfig_dev@localhost:5433/langconfig_test"))
    engine = create_engine(url.set(drivername="postgresql"), poolclass=NullPool)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS egen_api_tokens"))
    except OperationalError:
        pytest.skip("Disposable test PostgreSQL is unavailable")
    metadata.create_all(engine)
    yield engine
    metadata.drop_all(engine)
    engine.dispose()


def test_service_token_lifecycle(engine, caplog):
    caplog.set_level(logging.DEBUG)
    tokens = ServiceTokens(engine)
    identifier, token = tokens.create("ci", ["admin", "runs:read"])
    principal = tokens.authenticate(token)
    assert principal.subject == "service:ci" and principal.token_id == identifier
    assert principal.scopes == {"admin", "runs:read"}
    with engine.connect() as connection:
        stored = str(connection.execute(text("SELECT * FROM egen_api_tokens")).fetchall())
    assert token not in stored and token not in str(tokens.list()) and token not in caplog.text
    assert tokens.list()[0]["last_used_at"] is not None
    _refused(tokens, token + "x", "jeton_inconnu")
    assert tokens.revoke(identifier) and not tokens.revoke(identifier)
    _refused(tokens, token, "jeton_revoque")


def test_service_token_expiry_and_rotation(engine):
    tokens = ServiceTokens(engine)
    identifier, token = tokens.create("ci", ["admin"])
    with engine.begin() as connection:
        connection.execute(update(api_tokens).values(expires_at=_now() - timedelta(seconds=1)))
    _refused(tokens, token, "jeton_expire")
    with pytest.raises(ValueError):
        tokens.rotate(identifier)

    identifier, old = tokens.create("robot", ["admin"])
    _, new = tokens.rotate(identifier, overlap_hours=1)
    assert tokens.authenticate(old).subject == tokens.authenticate(new).subject == "service:robot"
    identifier, old = tokens.create("robot2", ["admin"])
    _, new = tokens.rotate(identifier)
    _refused(tokens, old, "jeton_revoque")
    assert tokens.authenticate(new)


@pytest.mark.parametrize(("name", "scopes", "days"), [("", ["a"], 1), ("x", [], 1), ("x", ["A B"], 1), ("x", ["a"], 0), ("x", ["a"], 999)])
def test_service_token_refuses_invalid_input(engine, name, scopes, days):
    with pytest.raises(ValueError):
        ServiceTokens(engine).create(name, scopes, days)


def test_database_failure_refuses_access():
    broken = create_engine("postgresql://u:p@127.0.0.1:1/x", poolclass=NullPool)
    _refused(ServiceTokens(broken), "egen_" + "a" * 40, "verification_impossible")


def test_oidc_fetches_signing_keys_over_http():
    """Chemin réel : clés publiques lues à l'adresse JWKS et choisies par ``kid``."""
    import json
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key())) | {"kid": "k1", "use": "sig", "alg": "RS256"}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

        def do_GET(self) -> None:
            body = json.dumps({"keys": [jwk]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        adapter = OidcIdentity(ISSUER, AUDIENCE, f"http://127.0.0.1:{server.server_address[1]}/jwks")
        claims = {"iss": ISSUER, "aud": AUDIENCE, "sub": "amina", "exp": int(time.time()) + 60}
        assert adapter.authenticate(jwt.encode(claims, KEY, "RS256", headers={"kid": "k1"})).subject == "user:amina"
        _refused(adapter, jwt.encode(claims, KEY, "RS256", headers={"kid": "inconnue"}), "cle_de_signature_introuvable")
    finally:
        server.shutdown()
