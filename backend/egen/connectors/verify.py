# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Kit de conformité (T6.6) : appelle réellement un connecteur et contrôle chaque règle du contrat v1.

**À lancer contre un environnement d'essai** : les échantillons d'écriture sont exécutés pour de vrai.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx

from egen.connectors.api import probe
from egen.connectors.invocation import CallFailed, interpret
from egen.connectors.registry import ConnectorError, validate_manifest
from egen.egress.client import egress_client
from egen.tools.mcp_http import McpError, McpHttpClient, _render, from_manifest

RULES = ("manifest", "health", "authentication", "tools", "response", "pagination", "idempotency", "dry_run", "deadline")


def _headers(**changes: str) -> dict[str, str]:
    deadline = datetime.now(timezone.utc) + timedelta(seconds=60)
    base = {
        "traceparent": f"00-{uuid.uuid4().hex}-{uuid.uuid4().hex[:16]}-01", "Idempotency-Key": str(uuid.uuid4()),
        "X-Egen-Run-Id": "verify", "X-Egen-Actor": "connector-verify", "X-Egen-Scope": "global",
        "X-Egen-Dry-Run": "false", "X-Egen-Deadline": deadline.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return base | changes


async def _raw(client: McpHttpClient, tool: str, arguments: dict, headers: dict[str, str]) -> str:
    result = await client._session(lambda s: s.call_tool(tool, arguments), client.server.timeout, headers)
    return _render(result)


def _status(text: str) -> str:
    """``ok``, ``error`` ou ``hors_contrat``."""
    try:
        interpret(text)
        return "ok"
    except CallFailed as exc:
        return "hors_contrat" if exc.code == "invalid_response" else "error"


async def verify(manifest: dict, samples: dict[str, dict[str, Any]]) -> dict[str, list[str]]:
    """``{règle: [écarts]}`` ; une liste vide signifie que la règle est respectée."""
    report: dict[str, list[str]] = {rule: [] for rule in RULES}
    try:
        validate_manifest(manifest)
    except ConnectorError as exc:
        report["manifest"].append(str(exc))
        for rule in RULES[1:]:
            report[rule].append("non vérifiée : manifeste refusé")
        return report

    info = manifest["connector"]
    if await probe(info["health"], info["version"]) != "healthy":
        report["health"].append("santé absente, en échec ou version différente du manifeste")

    if info["auth"]["mode"] != "none":
        for label, value in (("sans jeton", {}), ("jeton faux", {"Authorization": "Bearer faux"})):
            try:
                async with egress_client(timeout=10) as http:
                    response = await http.post(info["endpoint"], json={}, headers=value)
                if response.status_code != 401:
                    report["authentication"].append(f"appel {label} : {response.status_code} au lieu de 401")
            except httpx.HTTPError as exc:
                report["authentication"].append(f"appel {label} : {type(exc).__name__}")

    client = McpHttpClient(from_manifest(manifest))
    try:
        served = {t.name: t for t in await client.list_tools(refresh=True)}
    except McpError as exc:
        report["tools"].append(str(exc))
        for rule in ("response", "pagination", "idempotency", "dry_run", "deadline"):
            report[rule].append("non vérifiée : la liste des outils est inaccessible")
        return report

    for tool in manifest["tools"]:
        name = tool["name"]
        if name not in served:
            report["tools"].append(f"{name} : annoncé mais absent du serveur")
            continue
        declared = set(tool["input_schema"].get("properties", {}))
        offered = set(served[name].inputSchema.get("properties", {}))
        if declared - offered or set(served[name].inputSchema.get("required", [])) - set(tool["input_schema"].get("required", [])):
            report["tools"].append(f"{name} : paramètres différents du manifeste")
        if name not in samples:
            if tool["risk"] != "destructive":
                report["tools"].append(f"{name} : aucun échantillon d'arguments fourni")
            continue
        arguments = samples[name]
        try:
            if tool["supports_dry_run"]:
                simulate = _headers(**{"X-Egen-Dry-Run": "true"})
                first = await _raw(client, name, arguments, simulate)
                second = await _raw(client, name, arguments, _headers(**{"X-Egen-Dry-Run": "true"}))
                flagged = _status(first) == "ok" and json.loads(first).get("dry_run") is True
                if not flagged:
                    report["dry_run"].append(f"{name} : la réponse ne signale pas la simulation")
                if first != second:
                    report["dry_run"].append(f"{name} : deux simulations diffèrent (la première a eu un effet)")
            if tool["risk"] != "read":
                past = _headers(**{"X-Egen-Deadline": "2000-01-01T00:00:00Z"})
                if _status(await _raw(client, name, arguments, past)) == "ok":
                    report["deadline"].append(f"{name} : exécuté après l'échéance")
            key = _headers()
            answer = await _raw(client, name, arguments, key)
            status = _status(answer)
            if status == "hors_contrat":
                report["response"].append(f"{name} : réponse hors contrat")
            elif status == "error" and tool["risk"] == "read":
                report["response"].append(f"{name} : l'échantillon de lecture échoue")
            if tool["idempotent"] and tool["risk"] != "read":
                if status != "ok":
                    report["idempotency"].append(f"{name} : l'échantillon d'écriture échoue, idempotence non vérifiable")
                elif await _raw(client, name, arguments, key) != answer:
                    report["idempotency"].append(f"{name} : même clé, réponse différente")
            if status == "ok" and json.loads(answer).get("next_cursor") is not None:
                if "cursor" not in declared:
                    report["pagination"].append(f"{name} : next_cursor sans paramètre « cursor »")
                else:
                    following = await _raw(client, name, {**arguments, "cursor": json.loads(answer)["next_cursor"]}, _headers())
                    if _status(following) != "ok" or following == answer:
                        report["pagination"].append(f"{name} : la page suivante ne progresse pas")
        except McpError as exc:
            report["response"].append(f"{name} : {exc}")
    return report
