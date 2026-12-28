# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrôle des outils : un rappel LangChain, déclenché avant **tout** outil (natif, MCP, personnalisé).

L'identité du lanceur est portée par une variable de contexte, héritée par les tâches d'arrière-plan. Sans identité
(authentification désactivée, ou exécution planifiée), rien n'est restreint.
"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.tools.base import ToolException
from langchain_core.tracers.context import register_configure_hook

from egen.authorization import audit
from egen.authorization.policy import ScopePolicy
from egen.identity.ports import Principal


class ToolAuthorization(BaseCallbackHandler):
    raise_error = True  # un refus interrompt l'outil
    run_inline = True

    def __init__(self, principal: Principal) -> None:
        self.principal = principal
        self.policy = ScopePolicy()

    def on_tool_start(self, serialized: dict[str, Any], input_str: str, *, inputs: dict[str, Any] | None = None, **kwargs: Any) -> None:
        name = str((serialized or {}).get("name") or kwargs.get("name") or "")
        decision = self.policy.tool(self.principal, name, inputs)
        if audit.must_record(decision):
            audit.record(self.principal, f"outil {name}", decision)
        if not decision.allowed:
            raise ToolException(f"Permission denied: tool '{name}' requires the '{decision.required}' scope.")


_current: ContextVar[ToolAuthorization | None] = ContextVar("egen_tool_authorization", default=None)
register_configure_hook(_current, inheritable=True)


def act_as(principal: Principal):
    """Restreint les outils à l'identité donnée dans le contexte courant ; retourne de quoi l'annuler."""
    return _current.set(ToolAuthorization(principal))


def release(token) -> None:
    _current.reset(token)


def current_principal() -> Principal | None:
    handler = _current.get()
    return handler.principal if handler else None
