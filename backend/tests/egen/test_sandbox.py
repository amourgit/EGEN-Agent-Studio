# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Garde-fous d'exécution (T4.8) : les tentatives d'évasion doivent échouer."""

from __future__ import annotations

import asyncio
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from egen.sandbox import files, process
from egen.sandbox.expressions import ExpressionError, evaluate
from egen.sandbox.profile import risky_enabled
from egen.sandbox.sql import bind
from tools import native_tools

STATE = {"retry_count": 1, "validation_passed": True, "messages": [SimpleNamespace(content="Done", type="ai")], "s": " Ok "}


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('state.get("retry_count", 0) < 3', True), ('state.get("validation_passed") == True', True),
        ('len(state.get("messages", [])) > 0', True), ('"done" in state["messages"][-1].content.lower()', True),
        ('state["s"].strip().upper() == "OK" and iteration >= 2 or False', True), ('max(1, 2) + abs(-3) * 2', 8),
        ('"a" if 1 < 2 < 3 else "b"', "a"), ("not state.get('missing')", True),
    ],
)
def test_workflow_expressions_still_work(source, expected):
    assert evaluate(source, {"state": STATE, "iteration": 2}) == expected


@pytest.mark.parametrize(
    "source",
    [
        "().__class__.__bases__[0].__subclasses__()", "state.__class__", "state.get.__self__", "__import__('os')",
        "open('/etc/passwd')", "eval('1')", "getattr(state, 'x')", "[c for c in ().__class__.__mro__]", "lambda: 1",
        "9**9**9", "'a' * 10**9", "[0] * 10**9", "'%1000000000d' % 1", "'{0.__class__}'.format(state)",
        "(x := 1)", "f'{state}'", "state.pop('retry_count')", "len(*state)", "max(state, key=len)", "{**state}",
        "a" * 600, "1+" * 200 + "1",
    ],
)
def test_escape_attempts_fail(source):
    with pytest.raises(Exception) as error:
        evaluate(source, {"state": dict(STATE)})
    assert isinstance(error.value, (ExpressionError, KeyError, TypeError))


def test_no_eval_or_exec_left_in_the_server():
    backend = Path(__file__).resolve().parents[2]
    found = [
        f"{p.relative_to(backend)}:{n}" for p in backend.rglob("*.py")
        if p.relative_to(backend).parts[0] not in ("tests", "scripts", "conftest.py")
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
        if re.search(r"(?<![\w.])(eval|exec)\(", line) and not line.strip().startswith("#")
    ]
    assert found == []


def _exported_route(condition: str, state: dict, name: str = "Test") -> str:
    """Génère réellement la méthode d'un nœud conditionnel, puis l'exécute."""
    from core.codegen.langgraph import LangGraphCodeGenerator

    generator = object.__new__(LangGraphCodeGenerator)
    code = generator._generate_node_method(
        {"node_id": "n1", "display_name": name, "node_type": "CONDITIONAL_NODE", "metadata": {"condition": condition}})
    import logging
    import textwrap

    namespace: dict = {"logger": logging.getLogger("x"), "Dict": dict, "Any": object, "WorkflowState": dict, "WorkflowContext": object}
    exec(compile(textwrap.dedent(code), "exported", "exec"), namespace)
    method = next(v for k, v in namespace.items() if k.startswith("node_"))
    return asyncio.run(method(None, state, None))["conditional_route"]


def test_exported_condition_still_works():
    assert _exported_route('state.get("n", 0) < 3', {"n": 1}) == "true"
    assert _exported_route('state.get("n", 0) < 3', {"n": 5}) == "false"


def test_exported_node_name_cannot_inject_code():
    assert _exported_route("1 == 1", {}, 'a"""\nraise SystemExit(7)\n"""{x}') == "true"


@pytest.mark.parametrize("payload", ['"\n    raise SystemExit(7)\n    x = "', "__import__('os').system('id')", "1\nraise SystemExit(7)"])
def test_exported_condition_cannot_inject_code(payload):
    assert _exported_route(payload, {}) == "false"


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = tmp_path / "outputs"
    (root / "sub").mkdir(parents=True)
    (root / "sub" / "ok.txt").write_text("contenu autorisé")
    (tmp_path / "secret.txt").write_text("secret-hors-zone")
    (root / "lien").symlink_to(tmp_path / "secret.txt")
    (root / "dossier").symlink_to(tmp_path)
    monkeypatch.setattr(files, "WORKSPACE", root)
    monkeypatch.setenv("EGEN_TOOLS_CONFINE", "true")
    monkeypatch.delenv("EGEN_TOOLS_ALLOWED_PATHS", raising=False)
    return root


@pytest.mark.parametrize("path", ["../secret.txt", "lien", "dossier/secret.txt", "sub/../../secret.txt", "/etc/passwd"])
def test_file_tools_stay_in_the_workspace(workspace, path):
    for tool, args in (("read_file", {"file_path": path}), ("grep", {"pattern": "secret|root", "path": path})):
        result = str(native_tools.load_native_tools([tool])[0].invoke(args))
        assert "secret-hors-zone" not in result and "root:x:" not in result


def test_file_tools_still_read_the_workspace(workspace):
    tools = {t.name: t for t in native_tools.load_native_tools(["read_file", "grep", "glob", "ls"])}
    assert "contenu autorisé" in str(tools["read_file"].invoke({"file_path": "sub/ok.txt"}))
    listing = str(tools["glob"].invoke({"pattern": "../*", "path": "."}))
    assert "secret.txt" not in listing
    assert "secret-hors-zone" not in str(tools["grep"].invoke({"pattern": "secret", "path": "."}))


@pytest.mark.parametrize(("env", "active"), [({}, False), ({"ENVIRONMENT": "production"}, True), ({"EGEN_AUTH_MODE": "tokens"}, True)])
def test_confinement_default(monkeypatch, env, active):
    for name in ("ENVIRONMENT", "EGEN_AUTH_MODE", "EGEN_TOOLS_CONFINE"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    assert files.confinement_active() is active


def test_calculator_is_bounded():
    calculator = native_tools.load_native_tools(["calculator"])[0]
    assert calculator.invoke({"expression": "2**10"}) == "1024"
    for expression in ("9**9**9", "2**100000", "(10**1000)**1000"):
        assert calculator.invoke({"expression": expression}).startswith("Error")


def test_sql_values_are_bound_not_pasted():
    attack = "x'; DROP TABLE users; --"
    assert bind("SELECT * FROM u WHERE name = '{name}' AND id = {id}", {"name": attack, "id": 2}, "numeric") == (
        "SELECT * FROM u WHERE name = $1 AND id = $2", [attack, 2])
    assert bind("SELECT '{{}}' FROM u WHERE a LIKE 'x%' AND b = {b}", {"b": 1}, "format") == (
        "SELECT '{}' FROM u WHERE a LIKE 'x%%' AND b = %s", [1])
    with pytest.raises(ValueError):
        bind("SELECT {absent}", {}, "numeric")


def test_subprocess_gets_no_platform_secret(monkeypatch):
    for name in ("DATABASE_URL", "APP_ENCRYPTION_KEY", "OPENAI_API_KEY", "EGEN_AUTH_MODE"):
        monkeypatch.setenv(name, "canari")
    env = process.clean_env({"GITHUB_TOKEN": "fourni"})
    assert "canari" not in env.values() and env["GITHUB_TOKEN"] == "fourni" and "PATH" in env


@pytest.mark.parametrize("command", [["bash", "-c", "id"], ["/bin/sh"], ["curl"], []])
def test_only_listed_commands(monkeypatch, command):
    monkeypatch.delenv("EGEN_MCP_ALLOWED_COMMANDS", raising=False)
    with pytest.raises(PermissionError):
        process.check_command(command)
    process.check_command(["/usr/bin/npx", "-y", "x"])


def test_risky_tools_need_an_explicit_setting_in_production(monkeypatch, caplog):
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.delenv("EGEN_RISKY_TOOLS", raising=False)
    assert not risky_enabled("mcp") and not risky_enabled("codex")
    from services.codex_harness import CodexHarnessError, codex_harness

    with pytest.raises(CodexHarnessError, match="disabled"):
        codex_harness.start_exec_run("ne pas exécuter")
    monkeypatch.setenv("EGEN_RISKY_TOOLS", "mcp")
    assert risky_enabled("mcp") and not risky_enabled("codex") and "activé explicitement" in caplog.text


@pytest.mark.parametrize(
    ("environment", "command"), [("production", ["npx", "-y", "serveur"]), ("development", ["bash", "-c", "id"])]
)
def test_mcp_server_is_not_launched(monkeypatch, environment, command):
    from services.mcp_manager import MCPServer

    launched: list = []

    async def record(*args, **kwargs):
        launched.append(args)
        raise AssertionError("aucun processus ne doit être lancé")

    async def no_wait(*args):
        return None

    monkeypatch.setenv("ENVIRONMENT", environment)
    monkeypatch.delenv("EGEN_RISKY_TOOLS", raising=False)
    monkeypatch.delenv("EGEN_MCP_ALLOWED_COMMANDS", raising=False)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", record)
    monkeypatch.setattr(asyncio, "sleep", no_wait)
    server = MCPServer(SimpleNamespace(
        server_id="s", display_name="S", command=command, env_vars={}, capabilities=[]))
    try:
        started = asyncio.run(server.start())
    except Exception:  # noqa: BLE001 - refus remonté tel quel
        started = False
    assert not started and launched == []
