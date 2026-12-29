# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Point unique d'approbation : un rappel LangChain exécuté avant **tout** outil, quel que soit le chemin de l'agent."""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import time
from contextvars import ContextVar
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.tools.base import ToolException
from langchain_core.tracers.context import register_configure_hook

from egen.approvals import store as approval_store
from egen.authorization.policy import tool_risk
from egen.authorization.tools import current_principal
from egen.sandbox.profile import hardened

logger = logging.getLogger("egen.approvals")

DEFAULT_TIMEOUT = 900.0
POLL_SECONDS = 1.0


def enforced(name: str) -> bool:
    """Toujours pour les connecteurs ; pour les autres outils dès que la plateforme est protégée."""
    switch = os.getenv("EGEN_APPROVALS", "").strip().lower()
    if name.startswith("mcp__") or switch in ("on", "true", "1"):
        return True
    return hardened() or os.getenv("EGEN_AUTH_MODE", "").strip() not in ("", "none")


def required_risk(name: str, inputs: dict[str, Any] | None) -> str | None:
    """Classe de l'outil si une approbation est nécessaire, sinon ``None``. ``destructive`` n'est pas désactivable."""
    risk = tool_risk(name, inputs)
    listed = {t.strip() for t in os.getenv("EGEN_APPROVAL_TOOLS", "").split(",") if t.strip()}
    writes = "write" in {c.strip() for c in os.getenv("EGEN_APPROVAL_CLASSES", "").split(",")}
    if risk == "destructive" or name in listed or (writes and risk == "write"):
        return risk or "write"
    return None


def timeout_seconds() -> float:
    try:
        return min(max(float(os.getenv("EGEN_APPROVAL_TIMEOUT_SECONDS", "") or DEFAULT_TIMEOUT), 1.0), 86_400.0)
    except ValueError:
        return DEFAULT_TIMEOUT


def max_waiting() -> int:
    """Une attente occupe un fil d'exécution : en garder pour le reste de l'application."""
    return max(2, min(32, (os.cpu_count() or 1) + 4) - 4)


_waiting = 0
_lock = threading.Lock()


class ApprovalGate(BaseCallbackHandler):
    """Rappel **synchrone** : la bibliothèque avale les refus d'un rappel asynchrone lors d'un appel synchrone.

    ``run_inline=False`` : depuis du code asynchrone, l'attente se fait dans un fil d'exécution, sans bloquer la boucle.
    """

    raise_error = True  # un refus interrompt l'outil
    run_inline = False

    def on_tool_start(self, serialized: dict[str, Any], input_str: str, *, inputs: dict[str, Any] | None = None,
                      metadata: dict[str, Any] | None = None, **kwargs: Any) -> None:
        global _waiting
        name = str((serialized or {}).get("name") or kwargs.get("name") or "")
        if not enforced(name):
            return
        risk = required_risk(name, inputs)
        if risk is None:
            return
        refused = f"Tool '{name}' was not executed"
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:  # appel synchrone depuis la boucle : attendre la bloquerait, donc personne ne pourrait approuver
            raise ToolException(f"{refused}: it needs human approval and cannot wait here.")
        with _lock:
            if _waiting >= max_waiting():
                raise ToolException(f"{refused}: too many actions are already waiting for approval.")
            _waiting += 1
        try:
            row = self._decision(name, risk, inputs if inputs is not None else {"input": input_str},
                                 str((metadata or {}).get("thread_id") or "unscoped"))
        finally:
            with _lock:
                _waiting -= 1
        if row is not None:
            reason = f" Reason: {row['reason']}" if row.get("reason") else ""
            raise ToolException(f"{refused}: approval {row['state']}.{reason}")

    @staticmethod
    def _decision(name: str, risk: str, arguments: Any, run_id: str) -> dict | None:
        """``None`` : approuvé (et consommé). Sinon la demande refusée."""
        principal = current_principal()
        try:
            store = approval_store.default_store()
            identifier = store.request(run_id, name, risk, arguments,
                                       principal.subject if principal else "system", timeout_seconds())
            logger.warning("Approbation requise : %s (%s), demande %s", name, risk, identifier)
            while (row := store.get(identifier)) is not None and row["state"] == "pending":
                time.sleep(POLL_SECONDS)
            if row is not None and row["state"] == "approved" and store.consume(identifier):
                return None
            return row or {"state": "missing"}
        except Exception:  # noqa: BLE001 - sans certitude, l'action n'a pas lieu
            logger.error("Approbation impossible à vérifier : outil %s refusé", name, exc_info=True)
            raise ToolException(f"Tool '{name}' needs human approval, which could not be checked.") from None


# Valeur par défaut du contexte : le contrôle s'applique aussi aux exécutions sans requête (planificateur, travailleur).
_gate: ContextVar[ApprovalGate | None] = ContextVar("egen_approval_gate", default=ApprovalGate())
register_configure_hook(_gate, inheritable=True)
