# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Enveloppe, résilience et simulation (T6.3 à T6.5), avec le connecteur de référence lancé réellement."""

from __future__ import annotations

import asyncio
import json
import re
import socket
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest
from fastapi import BackgroundTasks, FastAPI
from fastapi.testclient import TestClient
from langchain_core.tools import StructuredTool

from egen.authorization import audit
from egen.authorization.tools import act_as, release
from egen.connectors import context, invocation
from egen.connectors.invocation import Breaker, CallFailed, ToolPolicy, idempotency_key, invoke
from egen.identity.ports import Principal
from egen.tools import mcp_http

REFERENCE = Path(__file__).resolve().parents[3] / "examples/connector-reference"
RECORDER = textwrap.dedent('''
    import json, sys
    sys.path.insert(0, sys.argv[1])
    import uvicorn, connector
    inner = connector.build_app()

    async def app(scope, receive, send):
        if scope["type"] == "http" and scope["path"] == "/mcp":
            with open(sys.argv[3], "a") as log:
                log.write(json.dumps({k.decode(): v.decode() for k, v in scope["headers"]}) + "\\n")
        await inner(scope, receive, send)

    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[2]), log_level="warning")
''')


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    invocation.breakers.clear()
    invocation._rates.clear()
    monkeypatch.setattr(audit, "record", lambda *args: None)
    monkeypatch.setattr(invocation, "BACKOFF", 0.01)
    monkeypatch.delenv("EGEN_DRY_RUN_UNSUPPORTED", raising=False)


@pytest.fixture
def platform(tmp_path, monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    script, log = tmp_path / "rec.py", tmp_path / "headers.jsonl"
    script.write_text(RECORDER)
    log.touch()
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("REFERENCE_TOKEN", "canari-ref")
    monkeypatch.setenv("MCP_SECRET_REFERENCE", "canari-ref")
    monkeypatch.setenv("EGEN_EGRESS_ALLOW", f"127.0.0.1:{port}")
    process = subprocess.Popen([sys.executable, str(script), str(REFERENCE), str(port), str(log)])
    for _ in range(150):
        try:
            socket.create_connection(("127.0.0.1", port), 0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    manifest = json.loads((REFERENCE / "manifest.json").read_text())
    manifest["connector"]["endpoint"] = f"http://127.0.0.1:{port}/mcp"
    monkeypatch.setattr(mcp_http, "_active_connectors", lambda: {"reference": manifest})
    monkeypatch.delenv("EGEN_MCP_HTTP_CONFIG", raising=False)

    def headers() -> list[dict]:
        return [json.loads(line) for line in log.read_text().splitlines()]

    yield headers
    process.kill()
    process.wait()


async def _tools(*names: str) -> dict[str, StructuredTool]:
    found = await mcp_http.load_mcp_tools([f"mcp__reference__{n}" for n in names])
    return {t.name.rsplit("__", 1)[1]: t for t in found}


def _call(name: str, arguments: dict, call_id: str) -> dict:
    return {"type": "tool_call", "id": call_id, "name": f"mcp__reference__{name}", "args": arguments}


def test_connector_receives_the_full_envelope(platform):
    async def main():
        restriction = act_as(Principal("service:amina", "service", frozenset({"admin"})))
        try:
            tools = await _tools("create_item", "list_items")
            config = {"configurable": {"thread_id": "run-42", "project_id": 7}}
            first = await tools["create_item"].ainvoke(_call("create_item", {"name": "a"}, "c1"), config)
            again = await tools["create_item"].ainvoke(_call("create_item", {"name": "a"}, "c1"), config)
            for name in ("b", "c"):
                await tools["create_item"].ainvoke(_call("create_item", {"name": name}, f"c-{name}"), config)
            page = await tools["list_items"].ainvoke({})
            return first.content, again.content, page
        finally:
            release(restriction)

    first, again, page = asyncio.run(main())
    assert first == again and '"name": "a"' in first  # même appel rejoué : un seul effet, même réponse
    assert json.loads(page)["next_cursor"] == "b"
    calls = [h for h in platform() if h.get("x-egen-run-id") == "run-42"]
    sent = calls[0]
    assert sent["x-egen-actor"] == "service:amina" and sent["x-egen-scope"] == "project:7"
    assert sent["x-egen-dry-run"] == "false" and sent["authorization"] == "Bearer canari-ref"
    assert re.match(r"00-[0-9a-f]{32}-[0-9a-f]{16}-01$", sent["traceparent"]) and sent["x-egen-deadline"].endswith("Z")
    assert len({h["idempotency-key"] for h in calls}) == 3


def test_dry_run_has_no_effect_end_to_end(platform, monkeypatch):
    """De l'en-tête de la requête jusqu'au connecteur, à travers une tâche d'arrière-plan."""
    results: list[str] = []
    written: list[str] = []

    async def job():
        tools = await _tools("create_item", "list_items")
        results.append(await tools["create_item"].ainvoke({"name": "fantome"}))
        results.append(await tools["list_items"].ainvoke({}))
        ordinary = StructuredTool.from_function(func=lambda x: written.append(x), name="write_file", description="d")
        try:
            await ordinary.ainvoke({"x": "a"})
        except Exception as exc:  # noqa: BLE001
            results.append(str(exc))

    app = FastAPI()

    @app.post("/run")
    def run(background: BackgroundTasks):
        background.add_task(job)

    app.add_middleware(context.RunContextMiddleware)
    TestClient(app).post("/run", headers={"X-Egen-Dry-Run": "true"})
    created, listing, ordinary = results
    assert json.loads(created)["dry_run"] is True
    assert json.loads(listing)["data"] == []  # la lecture répond, et montre qu'aucune fiche n'a été créée
    assert "Dry run" in ordinary and written == []
    assert context.dry_run.get() is False


def test_unsupported_dry_run_is_blocked_or_simulated(monkeypatch):
    sent = []

    async def send(headers, deadline):
        sent.append(1)
        return '{"status": "ok", "data": 1}'

    async def main():
        return await invoke("c", "t", ToolPolicy(), {}, send, run_id="r", scope="global", call_id=None)

    token = context.dry_run.set(True)
    try:
        with pytest.raises(CallFailed, match="dry_run_unsupported"):
            asyncio.run(main())
        monkeypatch.setenv("EGEN_DRY_RUN_UNSUPPORTED", "simulate")
        assert json.loads(asyncio.run(main()))["dry_run"] is True
    finally:
        context.dry_run.reset(token)
    assert sent == []


def _run(policy: ToolPolicy, send, connector: str = "c"):
    return asyncio.run(invoke(connector, "t", policy, {}, send, run_id="r", scope="global", call_id="x"))


@pytest.mark.parametrize(("idempotent", "expected"), [(False, 1), (True, 3)])
def test_only_idempotent_tools_are_retried(idempotent, expected):
    keys = []

    async def send(headers, deadline):
        keys.append(headers["Idempotency-Key"])
        raise TimeoutError("slow")

    with pytest.raises(CallFailed) as error:
        _run(ToolPolicy(idempotent=idempotent), send)
    assert len(keys) == expected and len(set(keys)) == 1
    assert ("may or may not have happened" in str(error.value)) is not idempotent


def test_non_retryable_and_invalid_answers_are_not_retried():
    for reply in ('{"status":"error","error":{"code":"nope","message":"m","category":"client","retryable":false}}', "texte"):
        count = []

        async def send(headers, deadline, reply=reply, count=count):
            count.append(1)
            return reply

        with pytest.raises(CallFailed):
            _run(ToolPolicy(idempotent=True), send)
        assert len(count) == 1


def test_circuit_opens_then_recovers(monkeypatch):
    state = {"down": True, "calls": 0}

    async def send(headers, deadline):
        state["calls"] += 1
        if state["down"]:
            raise ConnectionError("refused")
        return '{"status": "ok", "data": "back"}'

    for _ in range(invocation.BREAKER_THRESHOLD):
        with pytest.raises(CallFailed, match="unavailable"):
            _run(ToolPolicy(), send)
    before = state["calls"]
    with pytest.raises(CallFailed, match="circuit_open"):
        _run(ToolPolicy(), send)
    assert state["calls"] == before  # rien n'est envoyé
    state["down"] = False
    invocation.breakers["c"].opened_at -= invocation.BREAKER_OPEN_SECONDS + 1
    assert "back" in _run(ToolPolicy(), send) and invocation.breakers["c"].failures == 0


def test_only_one_probe_while_half_open():
    breaker = Breaker()
    for _ in range(invocation.BREAKER_THRESHOLD):
        breaker.failure()
    breaker.opened_at -= invocation.BREAKER_OPEN_SECONDS + 1
    assert breaker.allow() and not breaker.allow()


def test_rate_limit_and_keys():
    async def send(headers, deadline):
        return '{"status": "ok", "data": 1}'

    _run(ToolPolicy(per_minute=1), send)
    with pytest.raises(CallFailed, match="rate_limited"):
        _run(ToolPolicy(per_minute=1), send)
    assert idempotency_key("r", "t", "c", {"a": 1}) == idempotency_key("r", "t", "c", {"a": 1})
    assert idempotency_key("r", "t", "c", {"a": 1}) != idempotency_key("r2", "t", "c", {"a": 1})
    assert idempotency_key("r", "t", None, {}) != idempotency_key("r", "t", None, {})
