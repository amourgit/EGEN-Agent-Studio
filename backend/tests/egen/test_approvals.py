# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Approbation humaine (T4.6). Exige un PostgreSQL jetable."""

from __future__ import annotations

import asyncio
import os

import pytest
from fastapi.testclient import TestClient
from langchain_core.tools import StructuredTool, ToolException
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.pool import NullPool

from egen.approvals import gate
from egen.approvals import store as approval_store
from egen.approvals.store import ApprovalStore, mask, metadata
from egen.authorization.policy import declare_tool_risk, required_scope


@pytest.fixture
def store(monkeypatch):
    url = make_url(os.getenv("TEST_DATABASE_URL", "postgresql://langconfig:langconfig_dev@localhost:5433/langconfig_test"))
    engine = create_engine(url.set(drivername="postgresql"), poolclass=NullPool)
    try:
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS egen_approvals"))
    except OperationalError:
        pytest.skip("Disposable test PostgreSQL is unavailable")
    metadata.create_all(engine)
    found = ApprovalStore(engine)
    monkeypatch.setattr(approval_store, "default_store", lambda: found)
    monkeypatch.setattr(gate, "POLL_SECONDS", 0.05)
    monkeypatch.setenv("EGEN_APPROVALS", "true")
    for name in ("EGEN_APPROVAL_CLASSES", "EGEN_APPROVAL_TOOLS", "EGEN_APPROVAL_TIMEOUT_SECONDS"):
        monkeypatch.delenv(name, raising=False)
    yield found
    metadata.drop_all(engine)
    engine.dispose()


def _tool(name: str, runs: list, asynchronous: bool = True) -> StructuredTool:
    def work(target: str) -> str:
        runs.append(target)
        return "fait"

    async def awork(target: str) -> str:
        return work(target)

    return StructuredTool.from_function(func=work, coroutine=awork if asynchronous else None, name=name, description="x")


async def _decide_when_pending(store, approve: bool) -> dict:
    while not (pending := store.list("pending")):
        await asyncio.sleep(0.05)
    assert store.decide(pending[0]["id"], approve, "service:chef", "motif")
    return pending[0]


@pytest.mark.parametrize("approve", [True, False])
def test_destructive_tool_waits_for_a_decision(store, approve):
    runs: list = []

    async def main():
        call = asyncio.create_task(_tool("outil_inconnu", runs).ainvoke({"target": "a"}))
        await asyncio.sleep(0.3)
        assert runs == []  # rien avant la décision
        await _decide_when_pending(store, approve)
        if approve:
            return await call
        with pytest.raises(ToolException, match="rejected.*motif"):
            await call

    asyncio.run(main())
    assert runs == (["a"] if approve else [])


def test_one_approval_allows_one_execution_and_resume_asks_again(store):
    runs: list = []
    config = {"configurable": {"thread_id": "run-1"}, "metadata": {"thread_id": "run-1"}}

    async def main():
        tool = _tool("delete_all", runs)
        first = asyncio.create_task(tool.ainvoke({"target": "a"}, config))
        await _decide_when_pending(store, True)
        await first
        again = asyncio.create_task(tool.ainvoke({"target": "a"}, config))  # reprise : nouvelle demande
        await asyncio.sleep(0.3)
        assert runs == ["a"] and len(store.list("pending")) == 1
        again.cancel()
        resumed = asyncio.create_task(tool.ainvoke({"target": "a"}, config))  # reprise après arrêt : même demande
        await asyncio.sleep(0.3)
        assert len(store.list("pending")) == 1
        await _decide_when_pending(store, False)
        with pytest.raises(ToolException):
            await resumed

    asyncio.run(main())
    assert runs == ["a"]


def test_no_answer_means_no(store, monkeypatch):
    monkeypatch.setenv("EGEN_APPROVAL_TIMEOUT_SECONDS", "1")
    runs: list = []
    with pytest.raises(ToolException, match="expired"):
        asyncio.run(_tool("delete_all", runs).ainvoke({"target": "a"}))
    assert runs == [] and not store.decide(store.list()[0]["id"], True, "tard")


def test_synchronous_calls_are_gated_too(store, monkeypatch):
    monkeypatch.setenv("EGEN_APPROVAL_TIMEOUT_SECONDS", "1")
    runs: list = []
    with pytest.raises(ToolException):
        _tool("delete_all", runs, asynchronous=False).invoke({"target": "a"})
    assert runs == []


def test_unverifiable_approval_refuses(monkeypatch):
    monkeypatch.setenv("EGEN_APPROVALS", "true")
    monkeypatch.setattr(approval_store, "default_store", lambda: (_ for _ in ()).throw(RuntimeError("base")))
    runs: list = []
    with pytest.raises(ToolException, match="could not be checked"):
        asyncio.run(_tool("delete_all", runs).ainvoke({"target": "a"}))
    assert runs == []


def test_policy_is_configuration_only(store, monkeypatch):
    declare_tool_risk("mcp__x__supprimer", "destructive")
    assert gate.required_risk("read_file", None) is None and gate.required_risk("write_file", None) is None
    assert gate.required_risk("mcp__x__supprimer", None) == "destructive"
    assert gate.required_risk("http_request", {"method": "DELETE"}) == "destructive"
    monkeypatch.setenv("EGEN_APPROVAL_CLASSES", "write")
    assert gate.required_risk("write_file", None) == "write"
    monkeypatch.setenv("EGEN_APPROVAL_TOOLS", "read_file")
    assert gate.required_risk("read_file", None) == "read"
    monkeypatch.setenv("EGEN_APPROVAL_CLASSES", "")
    assert gate.required_risk("mcp__x__supprimer", None) == "destructive"  # non désactivable
    for name in ("EGEN_APPROVALS", "EGEN_AUTH_MODE", "ENVIRONMENT"):
        monkeypatch.delenv(name, raising=False)
    assert not gate.enforced("outil_local") and gate.enforced("mcp__x__supprimer")


def test_secrets_are_masked():
    shown = mask({"api_key": "canari", "url": "postgresql://u:canari@h/db", "nested": {"password": "canari"}})
    assert "canari" not in str(shown)


def test_api(store, monkeypatch):
    from main import app

    monkeypatch.delenv("EGEN_AUTH_MODE", raising=False)
    identifier = store.request("r", "delete_all", "destructive", {}, "service:a", 60)
    client = TestClient(app)
    assert [i["id"] for i in client.get("/v1/approvals?state=pending").json()["items"]] == [identifier]
    assert client.post(f"/v1/approvals/{identifier}", json={"decision": "edit"}).status_code == 400
    assert client.post(f"/v1/approvals/{identifier}", json={"decision": "approve"}).json()["state"] == "approved"
    assert client.post(f"/v1/approvals/{identifier}", json={"decision": "reject"}).status_code == 409
    assert client.post("/v1/approvals/absent", json={"decision": "approve"}).status_code == 404
    assert required_scope("GET", "/v1/approvals") == "approvals:read"
    assert required_scope("POST", f"/v1/approvals/{identifier}") == "approvals:resolve"


def test_synchronous_call_in_a_thread_waits_and_from_the_loop_is_refused(store):
    runs: list = []
    tool = _tool("delete_all", runs, asynchronous=False)

    async def main():
        with pytest.raises(ToolException, match="cannot wait here"):
            tool.invoke({"target": "boucle"})
        call = asyncio.create_task(asyncio.to_thread(tool.invoke, {"target": "fil"}))
        await _decide_when_pending(store, True)
        await call

    asyncio.run(main())
    assert runs == ["fil"]


def test_number_of_waiting_actions_is_bounded(store, monkeypatch):
    monkeypatch.setattr(gate, "max_waiting", lambda: 0)
    runs: list = []
    with pytest.raises(ToolException, match="too many"):
        asyncio.run(_tool("delete_all", runs).ainvoke({"target": "a"}))
    assert runs == []
