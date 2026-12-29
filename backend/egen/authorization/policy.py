# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""``AuthorizationPort`` et l'adaptateur par défaut : portées par route et classes de risque des outils (T4.4).

Règle de sûreté : ce qui n'est pas classé exige ``admin``.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from egen.identity.ports import Principal

SCOPES = ("read", "execute", "write", "approve", "admin")  # API interne `/api` ; `admin` vaut toutes les autres
# API publique `/v1` (03-INTERFACES-EXTERNES §2.3) : appliquées par ses routes, à partir de T5.2.
V1_SCOPES = (
    "runs:create", "runs:read", "runs:cancel", "approvals:read", "approvals:resolve", "agents:read", "agents:write",
    "workflows:read", "workflows:write", "connectors:read", "connectors:write", "webhooks:manage", "tokens:manage",
)


@dataclass(frozen=True)
class Decision:
    allowed: bool
    required: str
    reason: str


class AuthorizationPort(Protocol):
    def route(self, principal: Principal, method: str, path: str) -> Decision: ...

    def tool(self, principal: Principal, name: str, inputs: Mapping[str, Any] | None) -> Decision: ...


# ---------------------------------------------------------------- routes
# Familles métier : lecture = `read`, modification = `write`.
BUSINESS = (
    "action-presets", "agents", "audio", "background-tasks", "chat", "checkpoints", "deepagents", "generation", "hitl",
    "images", "memory", "models", "orchestration", "output-schemas", "pii-profiles", "platform-brain", "presentations",
    "projects", "rag", "skills", "tasks", "workflows",
)
# Familles qui peuvent exécuter des commandes, lire le disque, changer les secrets ou agir vers l'extérieur.
# Valeur : portée de lecture ; toute modification exige `admin`.
SENSITIVE = {
    "settings": "read", "local-models": "read", "model-servers": "read", "custom-tools": "read", "workspace": "read",
    "repositories": "read", "triggers": "read", "schedules": "read", "webhooks": "read", "hermes": "read",
    "codex": "admin", "debug": "admin", "auth": "admin",
}
# Exceptions, évaluées en premier : (méthodes, chemin, portée)
_WRITES = {"POST", "PUT", "PATCH", "DELETE"}
EXCEPTIONS: tuple[tuple[set[str], re.Pattern[str], str], ...] = tuple(
    (methods, re.compile(pattern), scope)
    for methods, pattern, scope in (
        (_WRITES, r"^/api/hitl/.*(approve|reject)$", "approve"),
        (_WRITES, r"^/api/chat/[^/]+/approve$", "approve"),
        (_WRITES, r"^/api/orchestration/(execute|tasks/[^/]+/cancel)$", "execute"),
        (_WRITES, r"^/api/background-tasks(/.*)?$", "execute"),
        (_WRITES, r"^/api/(chat|generation|audio)(/.*)?$", "execute"),
        ({"GET"}, r"^/api/settings/(api-keys|browse-directories|local-models)/?$", "admin"),
        ({"GET"}, r"^/(docs|redoc)(/.*)?$|^/openapi\.json$|^/$", "read"),
        ({"GET"}, r"^/health/(detailed|metrics)$", "read"),
        ({"GET"}, r"^/v1/approvals(/.*)?$", "approvals:read"),
        ({"POST"}, r"^/v1/approvals/[^/]+$", "approvals:resolve"),
        ({"GET"}, r"^/v1/connectors(/.*)?$", "connectors:read"),
        ({"POST", "PATCH"}, r"^/v1/connectors(/.*)?$", "connectors:write"),
    )
)


def required_scope(method: str, path: str) -> str:
    method = "GET" if method == "HEAD" else method
    for methods, pattern, scope in EXCEPTIONS:
        if method in methods and pattern.match(path):
            return scope
    parts = path.split("/")
    family = parts[2] if len(parts) > 2 and parts[1] == "api" else ""
    if family in BUSINESS:
        return "read" if method == "GET" else "write"
    if family in SENSITIVE:
        return SENSITIVE[family] if method == "GET" else "admin"
    return "admin"


# ---------------------------------------------------------------- outils (classes de l'audit T1.5)
NEUTRAL_TOOLS = {"memory_store", "memory_recall", "reasoning_chain", "calculator", "get_current_time", "task", "write_todos"}
READ_TOOLS = {
    "web_search", "web_fetch", "read_file", "ls", "glob", "grep", "langconfig_search", "langconfig_validate_workflow",
    "langconfig_export_workflow", "codex_get_status",
}
WRITE_TOOLS = {"write_file", "edit_file", "generate_image", "langconfig_create_draft", "langconfig_apply_draft"}


# Classes déclarées par l'opérateur pour des outils distants (T5.11).
_DECLARED: dict[str, str] = {}
_SCOPE_OF_RISK = {"read": "read", "write": "write", "destructive": "admin"}


def declare_tool_risk(name: str, risk: str) -> None:
    _DECLARED[name] = _SCOPE_OF_RISK.get(risk, "admin")


def tool_scope(name: str, inputs: Mapping[str, Any] | None) -> str | None:
    """Portée exigée pour un outil ; ``None`` : sans effet. Outil inconnu (MCP, personnalisé) : ``admin``."""
    if name in NEUTRAL_TOOLS:
        return None
    if name in READ_TOOLS:
        return "read"
    if name in WRITE_TOOLS:
        return "write"
    if name == "http_request":
        method = str((inputs or {}).get("method", "GET")).upper()
        return "read" if method in ("GET", "HEAD") else "write" if method in ("POST", "PUT", "PATCH") else "admin"
    return _DECLARED.get(name, "admin")


def tool_risk(name: str, inputs: Mapping[str, Any] | None) -> str | None:
    """Classe de risque d'un outil ; ``None`` : sans effet. Non classé : ``destructive``."""
    scope = tool_scope(name, inputs)
    return None if scope is None else {"read": "read", "write": "write"}.get(scope, "destructive")


class ScopePolicy:
    @staticmethod
    def _decide(principal: Principal, required: str) -> Decision:
        if "admin" in principal.scopes:
            return Decision(True, required, "portee_admin")
        if required in principal.scopes:
            return Decision(True, required, "portee_accordee")
        return Decision(False, required, "portee_manquante")

    def route(self, principal: Principal, method: str, path: str) -> Decision:
        return self._decide(principal, required_scope(method, path))

    def tool(self, principal: Principal, name: str, inputs: Mapping[str, Any] | None) -> Decision:
        required = tool_scope(name, inputs)
        return Decision(True, "aucune", "outil_sans_effet") if required is None else self._decide(principal, required)
