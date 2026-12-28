# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Surveillance périodique des connecteurs actifs (T6.7), portée par le rôle qui planifie."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import uuid
from datetime import datetime, timezone

from egen.connectors.api import probe
from egen.connectors.registry import default_registry
from egen.tools.mcp_http import McpError, McpHttpClient, from_manifest

logger = logging.getLogger("egen.connectors")

DEFAULT_PERIOD = 30.0


def period() -> float:
    try:
        return max(float(os.getenv("EGEN_CONNECTOR_HEALTH_SECONDS", "") or DEFAULT_PERIOD), 1.0)
    except ValueError:
        return DEFAULT_PERIOD


def emit_health_changed(identifier: str, version: str, previous: str, current: str, detail: str) -> dict:
    """Événement CloudEvents. Livraison vers l'extérieur : avec les webhooks sortants (différés)."""
    event = {
        "specversion": "1.0", "id": str(uuid.uuid4()), "source": "egen/connectors", "type": "connector.health_changed",
        "time": datetime.now(timezone.utc).isoformat(), "subject": identifier,
        "data": {"version": version, "previous": previous, "current": current, "detail": detail},
    }
    logger.warning("EVENT %s", json.dumps(event, ensure_ascii=False))
    return event


async def check(manifest: dict) -> tuple[str, str]:
    """``unhealthy`` : santé en échec. ``degraded`` : santé correcte mais outils manquants ou illisibles."""
    info = manifest["connector"]
    if await probe(info["health"], info["version"]) != "healthy":
        return "unhealthy", "health check failed"
    try:
        served = {t.name for t in await McpHttpClient(from_manifest(manifest)).list_tools(refresh=True)}
    except McpError as exc:
        return "degraded", str(exc)
    missing = sorted({t["name"] for t in manifest["tools"]} - served)
    return ("degraded", f"missing tools: {', '.join(missing)}") if missing else ("healthy", "")


async def check_all(registry=None) -> list[dict]:
    registry = registry or default_registry()
    rows = [r for r in await asyncio.to_thread(registry.latest) if r["enabled"]]
    events: list[dict] = []

    async def one(row: dict) -> None:
        status, detail = await check(row["manifest"])
        await asyncio.to_thread(registry.set_health, row["id"], row["version"], status)
        if status != row["health_status"]:
            events.append(emit_health_changed(row["id"], row["version"], row["health_status"], status, detail))
            retiring = [t["name"] for t in row["manifest"]["tools"] if t.get("deprecated")]
            if row["manifest"]["connector"].get("deprecated") or retiring:
                logger.warning("Connecteur %s : dépréciation annoncée %s", row["id"], ", ".join(retiring))

    await asyncio.gather(*(one(row) for row in rows))
    return events


async def _loop() -> None:
    while True:
        try:
            await check_all()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001 - la surveillance ne doit jamais s'arrêter
            logger.warning("Surveillance des connecteurs interrompue (%s)", type(exc).__name__)
        await asyncio.sleep(period())


_task: asyncio.Task | None = None


async def start() -> None:
    global _task
    _task = asyncio.create_task(_loop(), name="egen-connector-health")


async def stop() -> None:
    global _task
    if _task:
        _task.cancel()
        await asyncio.gather(_task, return_exceptions=True)
        _task = None
