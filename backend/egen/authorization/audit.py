# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Journal des décisions : tous les refus, et toute autorisation d'une action autre que la lecture.

Chaînage et export : T4.10.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, MetaData, String, Table, insert

from egen.authorization.policy import Decision
from egen.identity.ports import Principal

logger = logging.getLogger("egen.authorization")

metadata = MetaData()
audit_log = Table(
    "egen_audit_log",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("at", DateTime(timezone=True), nullable=False),
    Column("subject", String(200), nullable=False),
    Column("token_id", String(36)),
    Column("action", String(400), nullable=False),
    Column("required", String(20), nullable=False),
    Column("allowed", Boolean, nullable=False),
    Column("reason", String(40), nullable=False),
)


def must_record(decision: Decision) -> bool:
    return not decision.allowed or decision.required not in ("read", "aucune")


def record(principal: Principal, action: str, decision: Decision) -> None:
    """Lève si l'écriture échoue : une action sensible sans trace n'est pas exécutée."""
    from db.database import engine

    if not decision.allowed:
        logger.warning("Refus : %s, %s (%s requis, %s)", principal.subject, action[:400], decision.required, decision.reason)
    with engine.begin() as connection:
        connection.execute(insert(audit_log).values(
            at=datetime.now(timezone.utc), subject=principal.subject[:200], token_id=principal.token_id,
            action=action[:400], required=decision.required, allowed=decision.allowed, reason=decision.reason,
        ))
