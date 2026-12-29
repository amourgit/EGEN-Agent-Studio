# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Routes ``/v1/approvals`` (contrat OpenAPI)."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from egen.approvals import store as approval_store
from egen.connectors.api import problem

router = APIRouter(prefix="/v1/approvals", tags=["approvals"])


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: str
    reason: str | None = Field(default=None, max_length=2000)


def present(row: dict) -> dict:
    return {
        "id": row["id"], "run_id": row["run_id"], "tool": row["tool"], "risk": row["risk"], "arguments": row["arguments"],
        "state": row["state"], "requested_by": row["requested_by"], "decided_by": row["decided_by"],
        "created_at": row["created_at"].isoformat(), "expires_at": row["expires_at"].isoformat(),
    }


@router.get("")
def list_approvals(state: str | None = None, run_id: str | None = None, limit: int = 50):
    return {"items": [present(r) for r in approval_store.default_store().list(state, run_id, limit)], "next_cursor": None}


@router.post("/{approval_id}")
async def resolve_approval(approval_id: str, request: Request):
    try:
        body = Decision.model_validate(await request.json())
    except (ValidationError, ValueError):
        return problem(400, "invalid_request", "Corps de requête invalide.")
    if body.decision not in ("approve", "reject"):
        return problem(400, "unsupported_decision", "Décisions prises en charge : approve, reject.")
    store = approval_store.default_store()
    principal = request.scope.get("state", {}).get("principal")
    decided = store.decide(approval_id, body.decision == "approve",
                           principal.subject if principal else "development", body.reason)
    row = store.get(approval_id)
    if row is None:
        return problem(404, "not_found", "Demande inconnue.")
    if not decided:
        return problem(409, "already_decided", f"Demande déjà « {row['state']} ».")
    return JSONResponse(present(row))
