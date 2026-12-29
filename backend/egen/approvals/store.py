# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Demandes d'approbation durables : une approbation autorise **une** exécution."""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import JSON, Column, DateTime, MetaData, String, Table, insert, select, text, update
from sqlalchemy.engine import Engine

_SENSITIVE = re.compile(r"pass|secret|token|authorization|api[_-]?key|credential|connection_string", re.I)

metadata = MetaData()
approvals = Table(
    "egen_approvals",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("request_key", String(64), nullable=False),
    Column("run_id", String(200), nullable=False),
    Column("tool", String(200), nullable=False),
    Column("risk", String(12), nullable=False),
    Column("arguments", JSON, nullable=False),
    Column("requested_by", String(200), nullable=False),
    Column("state", String(10), nullable=False),  # pending, approved, rejected, expired
    Column("decided_by", String(200)),
    Column("reason", String(2000)),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("consumed_at", DateTime(timezone=True)),
)


def now() -> datetime:
    return datetime.now(timezone.utc)


def mask(value: Any, key: str = "") -> Any:
    """Arguments montrés à l'approbateur, sans les valeurs sensibles et bornés."""
    if _SENSITIVE.search(key):
        return "(masqué)"
    if isinstance(value, dict):
        return {str(k): mask(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [mask(v) for v in value[:100]]
    if isinstance(value, str):
        value = re.sub(r"://[^/@\s]+@", "://(masqué)@", value)
        return value if len(value) <= 2000 else value[:2000] + "…"
    return value if isinstance(value, (int, float, bool, type(None))) else str(value)[:2000]


class ApprovalStore:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def request(self, run_id: str, tool: str, risk: str, arguments: Any, requested_by: str, timeout: float) -> str:
        """Réutilise la demande **encore en attente** pour la même action de la même exécution (reprise)."""
        key = hashlib.sha256(json.dumps([run_id, tool, arguments], sort_keys=True, default=str).encode()).hexdigest()
        with self.engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"approval:{key}"})
            found = connection.execute(select(approvals.c.id).where(
                approvals.c.request_key == key, approvals.c.state == "pending", approvals.c.expires_at > now())).first()
            if found:
                return found.id
            identifier = str(uuid.uuid4())
            connection.execute(insert(approvals).values(
                id=identifier, request_key=key, run_id=run_id[:200], tool=tool[:200], risk=risk,
                arguments=mask(arguments), requested_by=requested_by[:200], state="pending",
                created_at=now(), expires_at=now() + timedelta(seconds=timeout),
            ))
        return identifier

    def _expire(self, connection) -> None:
        connection.execute(update(approvals).where(
            approvals.c.state == "pending", approvals.c.expires_at <= now()).values(state="expired"))

    def get(self, identifier: str) -> dict | None:
        with self.engine.begin() as connection:
            self._expire(connection)
            row = connection.execute(select(approvals).where(approvals.c.id == identifier)).first()
        return dict(row._mapping) if row else None

    def list(self, state: str | None = None, run_id: str | None = None, limit: int = 50) -> list[dict]:
        query = select(approvals).order_by(approvals.c.created_at.desc()).limit(min(max(limit, 1), 200))
        if state:
            query = query.where(approvals.c.state == state)
        if run_id:
            query = query.where(approvals.c.run_id == run_id)
        with self.engine.begin() as connection:
            self._expire(connection)
            return [dict(r._mapping) for r in connection.execute(query)]

    def decide(self, identifier: str, approve: bool, decided_by: str, reason: str | None = None) -> bool:
        """Une seule décision, avant l'échéance."""
        with self.engine.begin() as connection:
            result = connection.execute(update(approvals).where(
                approvals.c.id == identifier, approvals.c.state == "pending", approvals.c.expires_at > now()
            ).values(state="approved" if approve else "rejected", decided_by=decided_by[:200], reason=reason))
        return result.rowcount == 1

    def consume(self, identifier: str) -> bool:
        with self.engine.begin() as connection:
            result = connection.execute(update(approvals).where(
                approvals.c.id == identifier, approvals.c.state == "approved", approvals.c.consumed_at.is_(None)
            ).values(consumed_at=now()))
        return result.rowcount == 1


def default_store() -> ApprovalStore:
    from db.database import engine

    return ApprovalStore(engine)
