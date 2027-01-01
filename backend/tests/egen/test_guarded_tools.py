# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Moteur Google ADK réel : les contrôles des outils s'appliquent aussi (T4.4, T4.6)."""

from __future__ import annotations

import asyncio

import pytest
from google.adk.agents import LlmAgent
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from langchain_core.tools import tool

from core.runtimes.adk_runtime import GoogleADKRuntime
from egen.approvals import gate
from egen.authorization import audit
from egen.authorization.tools import act_as, release
from egen.identity.ports import Principal

calls: list[tuple[str, int]] = []


@tool
def erase_records(table: str, limit: int = 5) -> str:
    """Erase records."""
    calls.append((table, limit))
    return "erased"


class Scripted(BaseLlm):
    turn: int = 0
    seen: list = []

    async def generate_content_async(self, llm_request, stream=False):
        self.turn += 1
        if self.turn == 1:
            part = types.Part(function_call=types.FunctionCall(name="erase_records", args={"table": "t", "limit": 2}, id="c1"))
        else:
            self.seen.append(str(llm_request.contents[-1]))
            part = types.Part(text="done")
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


def _run_agent() -> Scripted:
    model = Scripted(model="scripted")

    async def main():
        service = InMemorySessionService()
        agent = LlmAgent(name="a", model=model, instruction="x", tools=GoogleADKRuntime._wrap_tools([erase_records]))
        runner = Runner(agent=agent, app_name="t", session_service=service)
        await service.create_session(app_name="t", user_id="u", session_id="s")
        message = types.Content(role="user", parts=[types.Part(text="go")])
        async for _ in runner.run_async(user_id="u", session_id="s", new_message=message):
            pass

    asyncio.run(main())
    return model


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    calls.clear()
    Scripted.seen = []
    monkeypatch.setattr(audit, "record", lambda *args: None)
    for name in ("EGEN_APPROVALS", "EGEN_AUTH_MODE", "EGEN_APPROVAL_CLASSES", "EGEN_APPROVAL_TOOLS"):
        monkeypatch.delenv(name, raising=False)


def test_arguments_reach_the_tool_unchanged():
    _run_agent()
    assert calls == [("t", 2)]


def test_approval_cannot_be_bypassed(monkeypatch):
    monkeypatch.setenv("EGEN_APPROVALS", "true")
    monkeypatch.setattr(gate.ApprovalGate, "_decision", staticmethod(lambda *args: {"state": "rejected"}))
    model = _run_agent()
    assert calls == [] and "approval rejected" in " ".join(model.seen)
    monkeypatch.setattr(gate.ApprovalGate, "_decision", staticmethod(lambda *args: None))
    _run_agent()
    assert calls == [("t", 2)]


def test_scopes_cannot_be_bypassed():
    restriction = act_as(Principal("service:t", "service", frozenset({"execute"})))
    try:
        model = _run_agent()
    finally:
        release(restriction)
    assert calls == [] and "requires the 'admin' scope" in " ".join(model.seen)
