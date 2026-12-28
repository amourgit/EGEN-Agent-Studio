# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Routes ``/v1/connectors`` (contrat : ``docs/egen/api/openapi-v1.yaml``). Erreurs au format « problem+json »."""

from __future__ import annotations

from typing import Any

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, ValidationError

from egen.connectors.registry import ConnectorError, default_registry
from egen.egress.client import egress_client

router = APIRouter(prefix="/v1/connectors", tags=["connectors"])


class Create(BaseModel):
    model_config = ConfigDict(extra="forbid")
    manifest: dict[str, Any]
    enabled: bool = False


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool
    version: str | None = None


def problem(status: int, code: str, detail: str) -> JSONResponse:
    return JSONResponse(
        {"type": "about:blank", "title": code.replace("_", " "), "status": status, "code": code, "detail": detail},
        status_code=status, media_type="application/problem+json",
    )


def present(row: dict) -> dict:
    checked = row["health_checked_at"]
    return {
        "id": row["id"], "version": row["version"], "enabled": row["enabled"], "manifest": row["manifest"],
        "health": {"status": row["health_status"], "checked_at": checked.isoformat() if checked else None},
    }


async def _body(request: Request, model):
    try:
        return model.model_validate(await request.json())
    except (ValidationError, ValueError):
        raise ConnectorError("invalid_request", "Corps de requête invalide.") from None


@router.get("")
def list_connectors(limit: int = 50, cursor: str | None = None):
    rows = [r for r in default_registry().latest() if not cursor or r["id"] > cursor]
    limit = min(max(limit, 1), 200)
    page = rows[:limit]
    return {"items": [present(r) for r in page], "next_cursor": page[-1]["id"] if len(rows) > limit else None}


@router.post("")
async def register_connector(request: Request):
    try:
        body = await _body(request, Create)
        row, created = default_registry().register(body.manifest, body.enabled)
    except ConnectorError as exc:
        return problem(exc.status, exc.code, str(exc))
    return JSONResponse(present(row), status_code=201 if created else 200)


@router.patch("/{connector_id}")
async def change_connector(connector_id: str, request: Request):
    try:
        body = await _body(request, Change)
        return present(default_registry().set_enabled(connector_id, body.enabled, body.version))
    except ConnectorError as exc:
        return problem(exc.status, exc.code, str(exc))


async def probe(url: str, version: str) -> str:
    """Contrat §4 : ``200`` et ``{"status": "healthy", "version": …}`` en moins de 5 s."""
    try:
        async with egress_client(timeout=5) as client:
            response = await client.get(url)
            data = response.json()
        ok = response.status_code == 200 and data.get("status") == "healthy" and data.get("version") == version
    except (httpx.HTTPError, ValueError, AttributeError):
        ok = False
    return "healthy" if ok else "unhealthy"


@router.get("/{connector_id}/health")
async def connector_health(connector_id: str):
    try:
        registry = default_registry()
        row = registry.get(connector_id)
    except ConnectorError as exc:
        return problem(exc.status, exc.code, str(exc))
    status = await probe(row["manifest"]["connector"]["health"], row["version"])
    checked = registry.set_health(row["id"], row["version"], status)
    return {"status": status, "checked_at": checked.isoformat()}
