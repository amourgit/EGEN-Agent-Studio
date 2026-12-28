# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Client MCP par HTTP (« streamable HTTP ») et outils d'agent ``mcp__<serveur>__<outil>`` (T5.11).

* une session par appel : un redémarrage du serveur ne laisse aucune session périmée ;
* **aucune relance automatique** : un outil qui modifie n'est jamais rejoué ;
* échéance globale par appel, concurrence bornée, sorties réseau contrôlées (T4.7) ;
* en-têtes d'authentification tirés de secrets ``MCP_SECRET_*`` uniquement.

Configuration : fichier JSON désigné par ``EGEN_MCP_HTTP_CONFIG``.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import re
import time
import uuid
from collections.abc import Mapping
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import anyio
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, StructuredTool, ToolException

from egen.authorization.policy import declare_tool_risk
from egen.connectors.invocation import CallFailed, ToolPolicy, invoke
from egen.egress.client import egress_client
from egen.sandbox.profile import hardened
from egen.secrets import FileSecretProvider

logger = logging.getLogger("egen.mcp")

PREFIX = "mcp__"
SECRET_PREFIX = "MCP_SECRET_"
MAX_RESULT = 100_000
CACHE_SECONDS = 60
_IDENTIFIER = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$")
_TOOL_NAME = re.compile(r"^[A-Za-z0-9_-]+$")


class McpError(Exception):
    """Erreur présentée à l'agent : jamais d'en-tête ni de secret dans le message."""


class McpTimeout(McpError):
    pass


class McpUnavailable(McpError):
    pass


@dataclass(frozen=True)
class McpServer:
    id: str
    url: str
    headers: Mapping[str, Mapping[str, str]] = field(default_factory=dict)  # nom -> {"secret": ..., "prefix": ...}
    timeout: float = 30
    concurrency: int = 8
    risk: Mapping[str, str] = field(default_factory=dict)  # outil -> read | write | destructive
    declared: frozenset[str] | None = None  # connecteur enregistré : seuls ces outils sont exposés
    managed: bool = False  # issu du registre : son activation est revérifiée à chaque appel
    policies: Mapping[str, ToolPolicy] = field(default_factory=dict)


def parse_config(data: Any) -> dict[str, McpServer]:
    """Valide toute la configuration ; une erreur la refuse entièrement."""
    if not isinstance(data, dict) or not isinstance(data.get("servers"), list):
        raise ValueError("forme attendue : {\"servers\": [...]}")
    servers: dict[str, McpServer] = {}
    for item in data["servers"]:
        unknown = set(item) - {"id", "url", "headers", "timeout", "concurrency", "risk"}
        if unknown:
            raise ValueError(f"champs inconnus : {', '.join(sorted(unknown))}")
        identifier, url = str(item.get("id", "")), str(item.get("url", ""))
        if not _IDENTIFIER.match(identifier) or identifier in servers:
            raise ValueError(f"identifiant invalide ou répété : {identifier!r} (minuscules, chiffres, « - »)")
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
            raise ValueError(f"{identifier} : adresse http(s) sans identifiants attendue")
        if hardened() and parts.scheme != "https":
            raise ValueError(f"{identifier} : https est obligatoire hors développement")
        headers = item.get("headers", {})
        for name, spec in headers.items():
            if not isinstance(spec, dict) or not str(spec.get("secret", "")).startswith(SECRET_PREFIX):
                raise ValueError(f"{identifier} : l'en-tête {name} doit citer un secret {SECRET_PREFIX}*")
        risk = item.get("risk", {})
        if set(risk.values()) - {"read", "write", "destructive"}:
            raise ValueError(f"{identifier} : classes de risque read, write, destructive")
        timeout, concurrency = float(item.get("timeout", 30)), int(item.get("concurrency", 8))
        if not 0 < timeout <= 600 or not 0 < concurrency <= 64:
            raise ValueError(f"{identifier} : timeout (0 à 600 s) ou concurrency (1 à 64) hors limites")
        servers[identifier] = McpServer(identifier, url, headers, timeout, concurrency, risk)
    return servers


def load_config(path: str | None = None) -> dict[str, McpServer]:
    path = path or os.getenv("EGEN_MCP_HTTP_CONFIG", "").strip()
    if not path:
        return {}
    return parse_config(json.loads(Path(path).read_text(encoding="utf-8")))


def from_manifest(manifest: dict) -> McpServer:
    """Connecteur enregistré (T6.2) vu comme un serveur MCP."""
    info, tools = manifest["connector"], manifest["tools"]
    auth = info["auth"]
    headers = {"Authorization": {"secret": auth["secret_ref"], "prefix": "Bearer "}} if auth["mode"] == "bearer" else {}
    return McpServer(
        info["id"], info["endpoint"], headers, max(float(t.get("timeout_seconds", 30)) for t in tools),
        info.get("concurrency", 8), {t["name"]: t["risk"] for t in tools}, frozenset(t["name"] for t in tools), True,
        {t["name"]: ToolPolicy(t["idempotent"], t["supports_dry_run"], float(t.get("timeout_seconds", 30)),
                               t.get("rate_limit", {}).get("per_minute"), t["risk"] == "read") for t in tools},
    )


def _active_connectors() -> dict[str, dict]:
    from egen.connectors.registry import default_registry

    return default_registry().active()


async def all_servers() -> dict[str, McpServer]:
    """Fichier de configuration puis registre ; à identifiant égal, le registre l'emporte."""
    try:
        servers = load_config()
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        logger.error("Configuration MCP refusée : %s", exc)
        servers = {}
    try:
        for identifier, manifest in (await asyncio.to_thread(_active_connectors)).items():
            servers[identifier] = from_manifest(manifest)
    except Exception as exc:  # noqa: BLE001 - registre indisponible : aucun connecteur enregistré
        logger.warning("Registre des connecteurs illisible (%s)", type(exc).__name__)
    return servers


def _secret(name: str) -> str:
    value = FileSecretProvider().get(name) or os.getenv(name)
    if not value:
        raise McpError(f"secret {name} absent")
    return value


def _render(result: Any) -> str:
    texts = [block.text for block in result.content if getattr(block, "type", None) == "text"]
    if len(texts) < len(result.content):
        texts.append(f"[{len(result.content) - len(texts)} non-text block(s) omitted]")
    if not texts and result.structuredContent is not None:
        texts = [json.dumps(result.structuredContent, ensure_ascii=False)]
    text = "\n".join(texts)
    return text if len(text) <= MAX_RESULT else text[:MAX_RESULT] + "\n[truncated]"


class McpHttpClient:
    def __init__(self, server: McpServer) -> None:
        self.server = server
        self._slots: dict[asyncio.AbstractEventLoop, asyncio.Semaphore] = {}
        self._tools: list[Any] = []
        self._listed_at = 0.0
        self._fingerprint = ""

    def _headers(self) -> dict[str, str]:
        return {name: spec.get("prefix", "") + _secret(spec["secret"]) for name, spec in self.server.headers.items()}

    def _slot(self) -> asyncio.Semaphore:
        loop = asyncio.get_running_loop()
        return self._slots.setdefault(loop, asyncio.Semaphore(self.server.concurrency))

    async def _session(self, operation, deadline: float, extra: Mapping[str, str] | None = None):
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client

        def factory(headers=None, timeout=None, auth=None):
            # Pas de redirection : les en-têtes d'authentification ne doivent pas suivre vers un autre hôte.
            return egress_client(timeout or deadline, headers=headers, auth=auth, follow_redirects=False)

        headers = {**(extra or {}), **self._headers()}  # l'authentification ne peut pas être écrasée
        try:
            async with self._slot():
                with anyio.fail_after(deadline):
                    async with streamablehttp_client(
                        self.server.url, headers=headers, timeout=deadline, sse_read_timeout=deadline,
                        httpx_client_factory=factory,
                    ) as (read, write, _):
                        async with ClientSession(read, write) as session:
                            await session.initialize()
                            return await operation(session)
        except TimeoutError:
            logger.warning("MCP %s : délai de %.0f s dépassé", self.server.id, deadline)
            raise McpTimeout(f"MCP server '{self.server.id}' did not answer within {deadline:.0f} s") from None
        except Exception as exc:  # noqa: BLE001 - dont les groupes d'exceptions de la bibliothèque
            logger.warning("MCP %s : indisponible (%s)", self.server.id, type(exc).__name__)
            raise McpUnavailable(f"MCP server '{self.server.id}' is unavailable") from None

    async def list_tools(self, refresh: bool = False) -> list[Any]:
        """Liste mise en cache 60 s ; un changement de schéma est journalisé."""
        if not refresh and self._tools and time.monotonic() - self._listed_at < CACHE_SECONDS:
            return self._tools
        result = await self._session(lambda s: s.list_tools(), self.server.timeout)
        declared = self.server.declared
        tools = [t for t in result.tools if _TOOL_NAME.match(t.name) and (declared is None or t.name in declared)]
        fingerprint = hashlib.sha256(
            json.dumps(sorted((t.name, t.inputSchema) for t in tools), sort_keys=True).encode()
        ).hexdigest()
        if self._fingerprint and fingerprint != self._fingerprint:
            logger.warning("MCP %s : la liste ou le schéma des outils a changé", self.server.id)
        self._tools, self._listed_at, self._fingerprint = tools, time.monotonic(), fingerprint
        return tools

    async def send(self, name: str, arguments: dict[str, Any], headers: Mapping[str, str], deadline: float) -> str:
        """Un envoi avec enveloppe ; pannes de transport traduites pour la couche de résilience."""
        try:
            result = await self._session(lambda s: s.call_tool(name, arguments), deadline, headers)
        except McpTimeout as exc:
            raise TimeoutError(str(exc)) from None
        except McpUnavailable as exc:
            raise ConnectionError(str(exc)) from None
        logger.info("MCP %s : outil %s appelé", self.server.id, name)
        return _render(result)

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> str:
        """Un seul envoi. En cas d'échec, l'action a pu avoir lieu : l'appelant ne doit pas la rejouer à l'aveugle."""
        result = await self._session(lambda s: s.call_tool(name, arguments), self.server.timeout)
        logger.info("MCP %s : outil %s appelé", self.server.id, name)
        if result.isError:
            raise McpError(f"Tool '{name}' failed: {_render(result)[:2000]}")
        return _render(result)

    def agent_tool(self, spec: Any) -> BaseTool:
        full_name = f"{PREFIX}{self.server.id}__{spec.name}"[:64]  # limite des fournisseurs de modèles
        risk = self.server.risk.get(spec.name, "destructive")
        declare_tool_risk(full_name, risk)

        async def run(config: RunnableConfig, **arguments: Any) -> str:
            # Sans approbation humaine (T4.6), une action destructive n'est jamais envoyée, quel que soit l'appelant.
            if risk == "destructive":
                logger.warning("MCP %s : outil destructif %s bloqué (approbation indisponible)", self.server.id, spec.name)
                raise ToolException(f"Tool '{spec.name}' is destructive and blocked until human approval exists.")
            try:
                if not self.server.managed:
                    return await self.call_tool(spec.name, arguments)
                # Désactivé ou remplacé pendant l'exécution : l'agent perd l'outil.
                if (await all_servers()).get(self.server.id) != self.server:
                    raise ToolException(f"Connector '{self.server.id}' is disabled or has changed.")
                configurable = (config or {}).get("configurable", {})
                metadata = (config or {}).get("metadata", {})
                project = configurable.get("project_id") or metadata.get("project_id")
                return await invoke(
                    self.server.id, spec.name, self.server.policies[spec.name], arguments,
                    lambda headers, deadline: self.send(spec.name, arguments, headers, deadline),
                    run_id=str(configurable.get("thread_id") or uuid.uuid4()),
                    scope=f"project:{project}" if project else "global",
                    call_id=_call_id.get(),
                )
            except (McpError, CallFailed) as exc:
                raise ToolException(str(exc)) from None

        return _RemoteTool(
            name=full_name, description=spec.description or spec.name, args_schema=spec.inputSchema,
            coroutine=run, handle_tool_error=True,
        )


_call_id: ContextVar[str | None] = ContextVar("egen_tool_call_id", default=None)


class _RemoteTool(StructuredTool):
    """Retient l'identifiant d'appel du modèle : il rend la clé d'idempotence stable."""

    async def arun(self, tool_input: Any, *args: Any, tool_call_id: str | None = None, **kwargs: Any) -> Any:
        token = _call_id.set(tool_call_id)
        try:
            return await super().arun(tool_input, *args, tool_call_id=tool_call_id, **kwargs)
        finally:
            _call_id.reset(token)


_clients: dict[tuple[str, str], McpHttpClient] = {}


def client_for(server: McpServer) -> McpHttpClient:
    key = (server.id, repr(server))
    return _clients.setdefault(key, McpHttpClient(server))


async def load_mcp_tools(names: list[str]) -> list[BaseTool]:
    """Outils demandés par un agent. Un serveur en panne ou un outil inconnu est journalisé et ignoré."""
    servers = await all_servers()
    tools: list[BaseTool] = []
    for name in names:
        identifier, _, tool_name = name.removeprefix(PREFIX).partition("__")
        server = servers.get(identifier)
        if server is None or not tool_name:
            logger.error("Outil MCP inconnu : %s", name)
            continue
        try:
            client = client_for(server)
            spec = next((t for t in await client.list_tools() if f"{PREFIX}{identifier}__{t.name}"[:64] == name[:64]), None)
        except McpError as exc:
            logger.error("Outil %s non chargé : %s", name, exc)
            continue
        if spec is None:
            logger.error("Outil absent du serveur : %s", name)
            continue
        tools.append(client.agent_tool(spec))
    return tools
