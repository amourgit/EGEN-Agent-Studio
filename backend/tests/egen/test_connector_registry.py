# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Registre des connecteurs (T6.2). Exige un PostgreSQL jetable."""

from __future__ import annotations

import asyncio
import copy
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from egen.connectors import ConnectorError, ConnectorRegistry
from egen.connectors import registry as registry_module
from egen.connectors.registry import metadata
from egen.identity.http import authenticator
from egen.tools import mcp_http

EXAMPLE = Path(__file__).resolve().parents[3] / "docs/egen/connecteurs/exemples/annuaire.json"


def manifest(version: str = "1.2.0", change=None) -> dict:
    data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    data["connector"]["version"] = version
    if change:
        change(data)
    return data


@pytest.fixture
def registry(monkeypatch):
    url = make_url(os.getenv("TEST_DATABASE_URL", "postgresql://langconfig:langconfig_dev@localhost:5433/langconfig_test"))
    engine = create_engine(url.set(drivername="postgresql"), poolclass=NullPool)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS egen_connectors"))
    except OperationalError:
        pytest.skip("Disposable test PostgreSQL is unavailable")
    metadata.create_all(engine)
    found = ConnectorRegistry(engine)
    monkeypatch.setattr(registry_module, "default_registry", lambda: found)
    monkeypatch.setattr("egen.connectors.api.default_registry", lambda: found)
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.delenv("EGEN_MCP_HTTP_CONFIG", raising=False)
    yield found
    metadata.drop_all(engine)
    engine.dispose()


def test_versions_and_activation(registry):
    row, created = registry.register(manifest())
    assert created and not row["enabled"] and registry.active() == {}
    assert registry.register(manifest())[1] is False  # rejouer : sans effet
    registry.set_enabled("annuaire", True)
    assert registry.active()["annuaire"]["connector"]["version"] == "1.2.0"
    registry.register(manifest("1.3.0"), enabled=True)
    assert registry.active()["annuaire"]["connector"]["version"] == "1.3.0"
    registry.set_enabled("annuaire", True, "1.2.0")  # retour arrière
    assert registry.active()["annuaire"]["connector"]["version"] == "1.2.0"
    registry.set_enabled("annuaire", False)
    assert registry.active() == {}


@pytest.mark.parametrize(
    ("version", "change", "code"),
    [
        ("1.2.0", lambda m: m["connector"].update(description="Autre description"), "version_exists"),
        ("1.1.0", None, "version_too_old"),
        ("1.3.0", lambda m: m["tools"].pop(), "major_version_required"),
        ("1.3.0", lambda m: m["tools"][0].update(risk="write"), "major_version_required"),
        ("1.3.0", lambda m: m["tools"][0]["input_schema"].update(required=["nom", "cursor"]), "major_version_required"),
        ("1.3.0", lambda m: m["tools"].append(copy.deepcopy(m["tools"][0])), "invalid_manifest"),
    ],
)
def test_refused_changes(registry, version, change, code):
    registry.register(manifest())
    with pytest.raises(ConnectorError) as error:
        registry.register(manifest(version, change))
    assert error.value.code == code


def test_major_version_allows_breaking_changes(registry):
    registry.register(manifest())
    assert registry.register(manifest("2.0.0", lambda m: m["tools"].pop()))[1]


def test_disabled_connector_is_withdrawn_from_agents(registry, monkeypatch):
    registry.register(manifest(), enabled=True)

    class Spec:
        name, description, inputSchema = "rechercher_personne", "x", {"type": "object", "properties": {}}

    calls = []

    async def fake_send(self, name, arguments, headers, deadline):
        calls.append(name)
        return '{"status": "ok", "data": "fait"}'

    monkeypatch.setattr(mcp_http.McpHttpClient, "send", fake_send)

    async def main():
        server = (await mcp_http.all_servers())["annuaire"]
        assert server.declared == {"rechercher_personne", "creer_fiche"} and server.managed
        tool = mcp_http.McpHttpClient(server).agent_tool(Spec())
        assert await tool.ainvoke({}) == '{"data": "fait"}'
        registry.set_enabled("annuaire", False)
        assert "disabled" in await tool.ainvoke({})  # agent déjà chargé
        assert "annuaire" not in await mcp_http.all_servers()

    asyncio.run(main())
    assert calls == ["rechercher_personne"]


def test_api_and_errors(registry, monkeypatch):
    from main import app

    monkeypatch.delenv("EGEN_AUTH_MODE", raising=False)
    client = TestClient(app)
    created = client.post("/v1/connectors", json={"manifest": manifest()})
    assert created.status_code == 201 and created.json()["health"]["status"] == "unknown"
    assert client.post("/v1/connectors", json={"manifest": manifest()}).status_code == 200
    assert client.patch("/v1/connectors/annuaire", json={"enabled": True}).json()["enabled"] is True
    assert [c["id"] for c in client.get("/v1/connectors").json()["items"]] == ["annuaire"]
    secret = manifest("9.0.0", lambda m: m["connector"]["auth"].update(secret_ref="canari-en-clair"))
    refused = client.post("/v1/connectors", json={"manifest": secret})
    assert refused.status_code == 400 and refused.headers["content-type"] == "application/problem+json"
    assert "canari-en-clair" not in refused.text
    assert client.patch("/v1/connectors/absent", json={"enabled": True}).status_code == 404
    health = client.get("/v1/connectors/annuaire/health").json()
    assert health["status"] == "unhealthy"  # hôte fictif : injoignable


def test_scopes_protect_the_api(registry, monkeypatch):
    from egen.authorization.policy import required_scope

    assert required_scope("GET", "/v1/connectors") == "connectors:read"
    assert required_scope("POST", "/v1/connectors") == "connectors:write"
    assert required_scope("PATCH", "/v1/connectors/annuaire") == "connectors:write"
    monkeypatch.setenv("EGEN_AUTH_MODE", "tokens")
    monkeypatch.setattr(authenticator, "_identity", None)
    from main import app

    assert TestClient(app).get("/v1/connectors").status_code == 401
