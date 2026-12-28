# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Client MCP HTTP (T5.11) contre un vrai serveur MCP lancé dans un processus séparé."""

from __future__ import annotations

import asyncio
import json
import logging
import socket
import subprocess
import sys
import textwrap
import time

import pytest

from egen.authorization.policy import tool_scope
from egen.tools.mcp_http import (
    McpError, McpHttpClient, McpTimeout, McpUnavailable, load_mcp_tools, parse_config,
)

SERVER = textwrap.dedent('''
    import asyncio, sys
    import uvicorn
    from mcp.server.fastmcp import FastMCP
    from starlette.responses import PlainTextResponse

    port, version = int(sys.argv[1]), sys.argv[2]
    mcp = FastMCP("t", stateless_http=True)

    @mcp.tool()
    async def echo(text: str) -> str:
        await asyncio.sleep(0.2)
        return "echo:" + text

    @mcp.tool()
    async def slow() -> str:
        await asyncio.sleep(30)
        return "trop tard"

    @mcp.tool()
    def boom() -> str:
        raise ValueError("panne métier")

    if version == "2":
        @mcp.tool()
        def added() -> str:
            return "x"

    inner = mcp.streamable_http_app()

    async def app(scope, receive, send):
        if scope["type"] == "http" and dict(scope["headers"]).get(b"authorization") != b"Bearer canari-mcp":
            return await PlainTextResponse("no", 401)(scope, receive, send)
        return await inner(scope, receive, send)

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
''')


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, tmp_path, port: int | None = None, version: str = "1") -> None:
        self.port = port or _free_port()
        script = tmp_path / "server.py"
        script.write_text(SERVER)
        self.process = subprocess.Popen([sys.executable, str(script), str(self.port), version],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(150):
            try:
                socket.create_connection(("127.0.0.1", self.port), 0.2).close()
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("serveur MCP de test non démarré")

    def stop(self) -> None:
        self.process.kill()
        self.process.wait()


def _config(port: int, **extra) -> dict:
    return {"servers": [{"id": "crm", "url": f"http://127.0.0.1:{port}/mcp", "timeout": 3,
                         "headers": {"Authorization": {"secret": "MCP_SECRET_CRM", "prefix": "Bearer "}},
                         "risk": {"echo": "read"}, **extra}]}


@pytest.fixture
def running(tmp_path, monkeypatch):
    server = Server(tmp_path)
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("EGEN_EGRESS_ALLOW", f"127.0.0.1:{server.port}")
    monkeypatch.setenv("MCP_SECRET_CRM", "canari-mcp")
    path = tmp_path / "mcp.json"
    path.write_text(json.dumps(_config(server.port)))
    monkeypatch.setenv("EGEN_MCP_HTTP_CONFIG", str(path))
    yield server, tmp_path
    server.stop()


def _client(port: int, **extra) -> McpHttpClient:
    return McpHttpClient(parse_config(_config(port, **extra))["crm"])


def test_concurrent_calls_and_agent_tool(running, caplog):
    server, _ = running
    caplog.set_level(logging.DEBUG)

    async def main():
        tools = await load_mcp_tools(["mcp__crm__echo", "mcp__crm__absent", "mcp__autre__x"])
        assert [t.name for t in tools] == ["mcp__crm__echo"]
        return await asyncio.gather(*[tools[0].ainvoke({"text": str(i)}) for i in range(10)])

    assert asyncio.run(main()) == [f"echo:{i}" for i in range(10)]
    assert tool_scope("mcp__crm__echo", None) == "read" and "canari-mcp" not in caplog.text


def test_deadline_business_error_and_stopped_server(running):
    server, _ = running

    async def main():
        client = _client(server.port)
        with pytest.raises(McpTimeout):
            await client.call_tool("slow", {})
        with pytest.raises(McpError, match="panne"):
            await client.call_tool("boom", {})
        client_long = _client(server.port, timeout=20)
        call = asyncio.create_task(client_long.call_tool("slow", {}))
        await asyncio.sleep(1)
        server.stop()  # arrêt en cours d'appel
        with pytest.raises((McpUnavailable, McpTimeout)):
            await call
        with pytest.raises(McpUnavailable):
            await client.call_tool("echo", {"text": "a"})

    asyncio.run(main())


def test_schema_change_is_detected(running, caplog):
    server, tmp_path = running

    async def main():
        client = _client(server.port)
        assert "added" not in [t.name for t in await client.list_tools()]
        server.stop()
        replacement = Server(tmp_path, server.port, "2")
        try:
            assert "added" in [t.name for t in await client.list_tools(refresh=True)]
        finally:
            replacement.stop()

    asyncio.run(main())
    assert "a changé" in caplog.text


def test_bad_secret_and_unlisted_destination(running, monkeypatch):
    server, _ = running
    monkeypatch.setenv("MCP_SECRET_CRM", "faux")
    with pytest.raises(McpUnavailable):
        asyncio.run(_client(server.port).list_tools())
    monkeypatch.setenv("MCP_SECRET_CRM", "canari-mcp")
    monkeypatch.setenv("EGEN_EGRESS_ALLOW", "")
    with pytest.raises(McpUnavailable):
        asyncio.run(_client(server.port).list_tools())


@pytest.mark.parametrize(
    "change",
    [{"id": "A B"}, {"url": "ftp://x"}, {"url": "https://u:p@x"}, {"timeout": 0}, {"autre": 1},
     {"headers": {"X": {"secret": "DATABASE_URL"}}}, {"risk": {"a": "libre"}}],
)
def test_unsafe_configuration_is_refused(monkeypatch, change):
    monkeypatch.setenv("ENVIRONMENT", "development")
    with pytest.raises(ValueError):
        parse_config({"servers": [{"id": "crm", "url": "https://x.test/mcp", **change}]})


def test_production_requires_https(monkeypatch):
    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(ValueError, match="https"):
        parse_config({"servers": [{"id": "crm", "url": "http://x.test/mcp"}]})


def test_agents_receive_remote_tools(running):
    """Chemin réel des agents : le chargeur d'outils de la fabrique."""
    from core.agents.factory import AgentFactory

    async def main():
        tools = await AgentFactory._load_native_tools(["mcp__crm__echo", "calculator"])
        by_name = {t.name: t for t in tools}
        assert {"mcp__crm__echo", "calculator"} <= set(by_name)
        return await by_name["mcp__crm__echo"].ainvoke({"text": "agent"})

    assert asyncio.run(main()) == "echo:agent"


@pytest.mark.parametrize("risk", [{}, {"echo": "destructive"}])
def test_destructive_or_undeclared_tools_are_blocked_even_for_admin(running, risk):
    server, _ = running

    async def main():
        client = _client(server.port, risk=risk)
        spec = next(t for t in await client.list_tools() if t.name == "echo")
        return await client.agent_tool(spec).ainvoke({"text": "a"})

    result = asyncio.run(main())
    assert "blocked" in result and "echo:a" not in result
