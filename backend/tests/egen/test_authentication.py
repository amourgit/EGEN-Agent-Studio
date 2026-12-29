# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Authentification de toutes les routes (T4.3)."""

from __future__ import annotations

import asyncio
import re

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

from egen.authorization import audit
from egen.identity.http import AuthenticationMiddleware, Authenticator, authenticator, is_public
from egen.identity.oauth_state import new_state, valid_state
from egen.identity.ports import IdentityError, Principal
from egen.identity.session import build_router

GOOD = "egen_bon"


@pytest.fixture(autouse=True)
def no_audit_database(monkeypatch):
    monkeypatch.setattr(audit, "record", lambda *args: None)


class FakeIdentity:
    def authenticate(self, token):
        if token != GOOD:
            raise IdentityError("jeton_inconnu")
        return Principal("service:test", "service", frozenset({"admin"}), "id-1")


# Toute route publique doit figurer ici : en ouvrir une nouvelle exige de modifier ce test.
EXPECTED_PUBLIC = {
    ("GET", "/health/"), ("GET", "/api/auth/session"), ("POST", "/api/auth/session"), ("DELETE", "/api/auth/session"),
    ("GET", "/api/auth/google/callback"), ("POST", "/api/webhooks/trigger/1"),
}


def test_every_declared_route_requires_authentication(monkeypatch):
    from main import app

    monkeypatch.setenv("EGEN_AUTH_MODE", "tokens")
    monkeypatch.setattr(authenticator, "_identity", FakeIdentity())
    client = TestClient(app, raise_server_exceptions=False)
    routes = [(method, re.sub(r"\{[^}]+\}", "1", route.path))
              for route in app.routes if getattr(route, "methods", None) for method in route.methods - {"HEAD", "OPTIONS"}]
    assert len(routes) > 100
    public = {(m, p) for m, p in routes if is_public(m, p)}
    assert public == EXPECTED_PUBLIC
    open_routes = [(m, p) for m, p in routes if (m, p) not in public and client.request(m, p).status_code != 401]
    assert open_routes == []


def _app(**env) -> tuple[TestClient, Authenticator]:
    auth = Authenticator({"EGEN_AUTH_MODE": "tokens", "ENVIRONMENT": "production", **env}, FakeIdentity())
    app = FastAPI()

    @app.api_route("/api/thing", methods=["GET", "POST"])
    def thing(request: Request):
        return {"who": request.state.principal.subject if auth.enforced else None}

    @app.get("/api/stream")
    def stream():
        return StreamingResponse(iter([b"data: 1\n\n"]), media_type="text/event-stream")

    app.add_middleware(AuthenticationMiddleware, authenticator=auth)
    app.include_router(build_router(auth))
    return TestClient(app), auth


def test_bearer_and_refusals():
    client, _ = _app()
    refused = client.get("/api/thing")
    assert refused.status_code == 401 and refused.headers["www-authenticate"] == "Bearer"
    assert client.get("/api/thing", headers={"Authorization": "Bearer faux"}).status_code == 401
    assert client.get("/api/thing", headers={"Authorization": f"Bearer {GOOD}"}).json() == {"who": "service:test"}
    assert client.get("/api/route-inconnue").status_code == 401  # une future route est protégée d'office


def test_browser_session_cookie_and_cross_site_protection():
    client, _ = _app()
    assert client.get("/api/auth/session").json()["authenticated"] is False
    assert client.post("/api/auth/session", headers={"Authorization": "Bearer faux"}).status_code == 401
    opened = client.post("/api/auth/session", headers={"Authorization": f"Bearer {GOOD}", "Origin": "http://testserver"})
    cookie = opened.headers["set-cookie"].lower()
    assert opened.status_code == 204 and "httponly" in cookie and "samesite=strict" in cookie and "path=/;" in cookie
    assert client.get("/api/auth/session").json()["subject"] == "service:test"
    assert client.get("/api/stream").text == "data: 1\n\n"  # EventSource : cookie seul
    assert client.post("/api/thing", headers={"Origin": "http://testserver"}).status_code == 200
    for headers in ({"Origin": "http://pirate.test"}, {"Origin": "http://testserver:9999"}, {}):
        assert client.post("/api/thing", headers=headers).status_code == 403
    client.delete("/api/auth/session")
    assert client.get("/api/thing").status_code == 401


def test_session_cannot_be_opened_from_another_site():
    client, _ = _app()
    headers = {"Authorization": f"Bearer {GOOD}", "Origin": "http://pirate.test"}
    assert client.post("/api/auth/session", headers=headers).status_code == 403


def test_repeated_bad_tokens_are_throttled():
    client, auth = _app()
    codes = [client.get("/api/thing", headers={"Authorization": "Bearer faux"}).status_code for _ in range(25)]
    assert codes[:20] == [401] * 20 and set(codes[20:]) == {429}


@pytest.mark.parametrize(
    ("env", "enforced"),
    [({}, False), ({"EGEN_AUTH_MODE": "none"}, False), ({"ENVIRONMENT": "production"}, True),
     ({"ENVIRONMENT": "production", "EGEN_AUTH_MODE": "none"}, True), ({"EGEN_AUTH_MODE": "tokens"}, True)],
)
def test_when_it_is_enforced(env, enforced):
    assert Authenticator(env).enforced is enforced


def test_invalid_mode_denies_everything():
    with pytest.raises(IdentityError, match="configuration_invalide"):
        asyncio.run(Authenticator({"EGEN_AUTH_MODE": "libre"}).verify("x", "a"))


def test_oauth_state_is_signed_and_expires(monkeypatch):
    state = new_state()
    assert valid_state(state)
    assert not valid_state(state[:-1] + ("0" if state[-1] != "0" else "1")) and not valid_state("é.é.é")
    assert not valid_state(None) and not valid_state("1.2")
    monkeypatch.setattr("time.time", lambda: 10**10)
    assert not valid_state(state)


def test_oauth_callback_never_echoes_input():
    from main import app

    client = TestClient(app, raise_server_exceptions=False)
    payload = "';alert(1)//<script>x</script>"
    for params in ({"code": "c", "error": payload}, {"code": "c", "error": payload, "state": new_state()}):
        response = client.get("/api/auth/google/callback", params=params)
        assert response.status_code == 200 and "alert(1)" not in response.text


def test_session_cookie_also_opens_the_v1_api():
    """Le cookie limité à `/api` n'était pas envoyé à `/v1` : l'écran d'approbation restait vide."""
    client, _ = _app()
    client.post("/api/auth/session", headers={"Authorization": f"Bearer {GOOD}", "Origin": "http://testserver"})
    assert client.get("/v1/route-quelconque").status_code == 404  # authentifié : on atteint le routage
