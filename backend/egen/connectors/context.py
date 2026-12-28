# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contexte d'exécution propagé aux appels (T6.3, T6.5) : simulation et trace, posés par la requête de lancement.

Les tâches d'arrière-plan héritent de ces variables, comme de l'identité.
"""

from __future__ import annotations

import re
import secrets
from contextvars import ContextVar
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.tools.base import ToolException
from langchain_core.tracers.context import register_configure_hook

from egen.authorization.policy import tool_scope

TRACEPARENT = re.compile(r"^00-(?!0{32})[0-9a-f]{32}-(?!0{16})[0-9a-f]{16}-[0-9a-f]{2}$")
dry_run: ContextVar[bool] = ContextVar("egen_dry_run", default=False)
trace: ContextVar[str | None] = ContextVar("egen_traceparent", default=None)


def traceparent() -> str:
    """Même identifiant de trace que la requête, nouveau segment à chaque appel."""
    current = trace.get()
    identifier = current.split("-")[1] if current else secrets.token_hex(16)
    return f"00-{identifier}-{secrets.token_hex(8)}-01"


class _DryRunGuard(BaseCallbackHandler):
    """En simulation, les outils ordinaires qui modifient sont refusés (les connecteurs gèrent leur propre simulation)."""

    raise_error = True
    run_inline = True

    def on_tool_start(self, serialized: dict[str, Any], input_str: str, *, inputs: dict[str, Any] | None = None, **kwargs: Any) -> None:
        name = str((serialized or {}).get("name") or "")
        if not name.startswith("mcp__") and tool_scope(name, inputs) in ("write", "admin"):
            raise ToolException(f"Dry run: tool '{name}' would modify something and was not executed.")


_guard: ContextVar[_DryRunGuard | None] = ContextVar("egen_dry_run_guard", default=None)
register_configure_hook(_guard, inheritable=True)


class RunContextMiddleware:
    """ASGI pur : lit ``X-Egen-Dry-Run`` et ``traceparent`` de la requête."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k: v.decode("latin-1") for k, v in scope["headers"]}
        simulated = headers.get(b"x-egen-dry-run", "").strip().lower() in ("true", "1")
        incoming = headers.get(b"traceparent", "")
        tokens = (dry_run.set(simulated), trace.set(incoming if TRACEPARENT.match(incoming) else None),
                  _guard.set(_DryRunGuard() if simulated else None))
        try:
            return await self.app(scope, receive, send)
        finally:
            dry_run.reset(tokens[0])
            trace.reset(tokens[1])
            _guard.reset(tokens[2])
