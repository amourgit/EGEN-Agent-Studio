# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Conformité (T6.6) et surveillance (T6.7) : le connecteur de référence passe, chaque défaut est détecté."""

from __future__ import annotations

import asyncio
import json
import socket
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from egen.connectors import health
from egen.connectors.verify import RULES, verify

REFERENCE = Path(__file__).resolve().parents[3] / "examples/connector-reference"
DEFECTIVE = textwrap.dedent('''
    import json, sys
    sys.path.insert(0, sys.argv[1])
    import uvicorn, connector
    defect, port = sys.argv[3], int(sys.argv[2])
    if defect == "health":
        connector.VERSION = "0.0.0"
    if defect == "tools":
        connector.mcp.remove_tool("create_item")
    if defect in ("response", "pagination"):
        connector.mcp.remove_tool("list_items")

        @connector.mcp.tool()
        def list_items(cursor: str = "") -> str:
            return "du texte" if defect == "response" else connector.ok([], next_cursor="a")
    if defect == "idempotency":
        connector.replies = type("Forgetful", (dict,), {"__setitem__": lambda *a: None})()
    if defect in ("dry_run", "deadline"):
        original = connector._once

        def once(ctx, action):
            if defect == "deadline":
                connector._expired = lambda ctx: False
                return original(ctx, action)
            return original(ctx, lambda apply: action(apply=True))

        connector._once = once
    app = connector.build_app()
    if defect == "authentication":
        inner = connector.mcp.streamable_http_app()
        guarded = app

        async def app(scope, receive, send):
            if scope["type"] == "http" and scope["path"] == "/health":
                return await guarded(scope, receive, send)
            await inner(scope, receive, send)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
''')


@pytest.fixture
def start(tmp_path, monkeypatch):
    processes = []
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("REFERENCE_TOKEN", "canari-ref")
    monkeypatch.setenv("MCP_SECRET_REFERENCE", "canari-ref")

    def run(defect: str = "none") -> tuple[dict, subprocess.Popen]:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        script = tmp_path / "defective.py"
        script.write_text(DEFECTIVE)
        process = subprocess.Popen([sys.executable, str(script), str(REFERENCE), str(port), defect])
        processes.append(process)
        for _ in range(150):
            try:
                socket.create_connection(("127.0.0.1", port), 0.2).close()
                break
            except OSError:
                time.sleep(0.1)
        monkeypatch.setenv("EGEN_EGRESS_ALLOW", f"127.0.0.1:{port}")
        manifest = json.loads((REFERENCE / "manifest.json").read_text())
        manifest["connector"].update(endpoint=f"http://127.0.0.1:{port}/mcp", health=f"http://127.0.0.1:{port}/health")
        return manifest, process

    yield run
    for process in processes:
        process.kill()
        process.wait()


SAMPLES = json.loads((REFERENCE / "verify.json").read_text())


def test_reference_connector_is_conformant(start):
    manifest, _ = start()
    report = asyncio.run(verify(manifest, SAMPLES))
    assert set(report) == set(RULES) and not any(report.values()), report


@pytest.mark.parametrize("rule", [r for r in RULES if r != "manifest"])
def test_each_violated_rule_fails(start, rule):
    manifest, _ = start(rule)
    report = asyncio.run(verify(manifest, SAMPLES))
    assert report[rule], report


def test_invalid_manifest_stops_verification(start):
    manifest, _ = start()
    del manifest["connector"]["health"]
    assert asyncio.run(verify(manifest, SAMPLES))["manifest"]


class Registry:
    def __init__(self, manifest):
        self.row = {"id": "reference", "version": "1.0.0", "manifest": manifest, "enabled": True, "health_status": "unknown"}

    def latest(self):
        return [dict(self.row)]

    def set_health(self, identifier, version, status):
        self.row["health_status"] = status


def test_stopping_a_connector_is_detected_within_the_period(start, monkeypatch):
    manifest, process = start()
    registry = Registry(manifest)
    monkeypatch.setattr(health, "default_registry", lambda: registry)
    monkeypatch.setenv("EGEN_CONNECTOR_HEALTH_SECONDS", "1")
    events: list = []
    real = health.emit_health_changed
    monkeypatch.setattr(health, "emit_health_changed", lambda *args: events.append(real(*args)))

    async def main():
        await health.start()
        try:
            for wanted in ("healthy", "unhealthy"):
                if wanted == "unhealthy":
                    process.kill()
                    process.wait()
                deadline = time.monotonic() + 8
                while registry.row["health_status"] != wanted and time.monotonic() < deadline:
                    await asyncio.sleep(0.1)
                assert registry.row["health_status"] == wanted
        finally:
            await health.stop()

    asyncio.run(main())
    assert [e["data"]["current"] for e in events] == ["healthy", "unhealthy"]
    assert events[0]["type"] == "connector.health_changed"


def test_missing_tool_means_degraded(start):
    manifest, _ = start("tools")
    assert asyncio.run(health.check(manifest))[0] == "degraded"


def test_unreachable_connector_shows_no_rule_as_passed(start):
    manifest, process = start()
    process.kill()
    process.wait()
    report = asyncio.run(verify(manifest, SAMPLES))
    assert all(report[rule] for rule in RULES if rule != "manifest"), report
