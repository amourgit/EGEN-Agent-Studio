# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Portées (T4.4) : matrice route × portée, outils, journal des décisions."""

from __future__ import annotations

import re

import pytest
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from langchain_core.tools import StructuredTool, ToolException

from egen.authorization import SCOPES, ScopePolicy, audit, required_scope, tool_scope
from egen.authorization.table import TARGET, render
from egen.authorization.tools import act_as, release
from egen.identity.http import AuthenticationMiddleware, Authenticator, authenticator, is_public
from egen.identity.ports import Principal


@pytest.fixture
def records(monkeypatch):
    seen: list[tuple] = []
    monkeypatch.setattr(audit, "record", lambda p, action, d: seen.append((p.subject, action, d.required, d.allowed, d.reason)))
    return seen


def _principal(*scopes: str) -> Principal:
    return Principal("service:t", "service", frozenset(scopes), "id")


class Identity:
    def authenticate(self, token):
        return _principal(*token.split("+"))


def test_route_table_is_up_to_date():
    """Une route ajoutée ou reclassée modifie la table : elle doit être relue et régénérée."""
    from main import app

    assert TARGET.read_text(encoding="utf-8") == render(app)


@pytest.mark.parametrize("scope", SCOPES)
def test_matrix_route_by_scope(monkeypatch, records, scope):
    from main import app

    monkeypatch.setenv("EGEN_AUTH_MODE", "tokens")
    monkeypatch.setattr(authenticator, "_identity", Identity())
    policy = ScopePolicy()
    for route in app.routes:
        for method in (getattr(route, "methods", None) or set()) - {"HEAD", "OPTIONS"}:
            path = re.sub(r"\{[^}]+\}", "1", route.path)
            if is_public(method, path):
                continue
            expected = scope == "admin" or required_scope(method, path) == scope
            assert policy.route(_principal(scope), method, path).allowed is expected, (method, path)
            if not expected:  # la route réelle refuse avant d'atteindre le code métier
                response = TestClient(app).request(method, path, headers={"Authorization": f"Bearer {scope}"})
                assert response.status_code == 403, (method, path, response.status_code)


@pytest.mark.parametrize(
    ("method", "path", "scope"),
    [
        ("GET", "/api/projects/", "read"), ("POST", "/api/projects/", "write"),
        ("POST", "/api/orchestration/execute", "execute"), ("POST", "/api/hitl/1/approve", "approve"),
        ("POST", "/api/chat/1/approve", "approve"), ("GET", "/api/settings/api-keys", "admin"),
        ("POST", "/api/custom-tools/", "admin"), ("GET", "/api/famille-inconnue", "admin"),
    ],
)
def test_sensitive_classification(method, path, scope):
    assert required_scope(method, path) == scope


@pytest.mark.parametrize(
    ("name", "inputs", "scope"),
    [
        ("calculator", None, None), ("web_fetch", None, "read"), ("write_file", None, "write"),
        ("http_request", {"method": "get"}, "read"), ("http_request", {"method": "POST"}, "write"),
        ("http_request", {"method": "DELETE"}, "admin"), ("outil_mcp_inconnu", None, "admin"),
    ],
)
def test_tool_classes(name, inputs, scope):
    assert tool_scope(name, inputs) == scope


def _tool(name: str) -> StructuredTool:
    return StructuredTool.from_function(func=lambda text: "fait", name=name, description="x")


def test_tools_follow_the_caller(records):
    restriction = act_as(_principal("execute", "read"))
    try:
        assert _tool("web_search").invoke({"text": "a"}) == "fait"
        with pytest.raises(ToolException, match="write"):
            _tool("write_file").invoke({"text": "a"})
    finally:
        release(restriction)
    assert _tool("write_file").invoke({"text": "a"}) == "fait"  # sans identité : inchangé
    assert records == [("service:t", "outil write_file", "write", False, "portee_manquante")]


def test_tools_in_background_tasks_keep_the_caller_rights(records):
    """Les workflows s'exécutent en tâche d'arrière-plan : la restriction doit les suivre."""
    outcomes: list[str] = []

    async def job():
        try:
            outcomes.append(await _tool("write_file").ainvoke({"text": "a"}))
        except ToolException:
            outcomes.append("refusé")

    app = FastAPI()

    @app.post("/api/orchestration/execute")
    def execute(background: BackgroundTasks):
        background.add_task(job)
        return {}

    app.add_middleware(AuthenticationMiddleware, authenticator=Authenticator({"EGEN_AUTH_MODE": "tokens"}, Identity()))
    client = TestClient(app)
    for token in ("execute", "execute+write"):
        assert client.post("/api/orchestration/execute", headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert outcomes == ["refusé", "fait"]


def test_decisions_are_recorded_except_allowed_reads(records):
    auth = Authenticator({"EGEN_AUTH_MODE": "tokens"}, Identity())
    assert auth.authorize(_principal("read"), "GET", "/api/projects/") is None
    assert auth.authorize(_principal("read"), "POST", "/api/projects/").status_code == 403
    assert auth.authorize(_principal("write"), "POST", "/api/projects/") is None
    assert records == [
        ("service:t", "POST /api/projects/", "write", False, "portee_manquante"),
        ("service:t", "POST /api/projects/", "write", True, "portee_accordee"),
    ]


def test_without_audit_a_sensitive_action_is_refused(monkeypatch):
    def broken(*args):
        raise RuntimeError("base indisponible")

    monkeypatch.setattr(audit, "record", broken)
    auth = Authenticator({"EGEN_AUTH_MODE": "tokens"}, Identity())
    assert auth.authorize(_principal("admin"), "POST", "/api/projects/").status_code == 503
    assert auth.authorize(_principal("read"), "GET", "/api/projects/") is None
