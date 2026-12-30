# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrôle d'un webhook entrant : signature, horodatage, anti-rejeu, taille (T4.12).

Format par défaut : ``X-Webhook-Timestamp`` (secondes Unix) et ``X-Webhook-Signature`` = HMAC-SHA256 de
``<horodatage>.<corps>``. Format ``github`` (configuration du déclencheur) : ``X-Hub-Signature-256`` sur le corps seul.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, delete, insert
from sqlalchemy.exc import IntegrityError

TOLERANCE_SECONDS = 300
RETENTION = timedelta(hours=24)

metadata = MetaData()
seen = Table(
    "egen_webhook_seen",
    metadata,
    Column("trigger_id", Integer, primary_key=True, autoincrement=False),
    Column("digest", String(64), primary_key=True),
    Column("seen_at", DateTime(timezone=True), nullable=False),
)


def max_bytes() -> int:
    try:
        return max(int(os.getenv("EGEN_WEBHOOK_MAX_BYTES", "") or 262_144), 1)
    except ValueError:
        return 262_144


def refuse(detail: str = "Invalid signature", status: int = 401) -> HTTPException:
    return HTTPException(status_code=status, detail=detail)


def verify(headers: Mapping[str, str], body: bytes, secret: str | None, scheme: str) -> str:
    """Retourne l'empreinte à mémoriser contre le rejeu, ou lève ``HTTPException``."""
    if not secret:  # secret absent ou illisible : aucune signature ne peut être vraie
        raise refuse("Authentication required")
    if scheme == "github":
        given, signed = headers.get("x-hub-signature-256", ""), body
    else:
        stamp = headers.get("x-webhook-timestamp", "")
        if not stamp.isdigit():
            raise refuse("Missing timestamp")
        if abs(time.time() - int(stamp)) > TOLERANCE_SECONDS:
            raise refuse("Expired timestamp")
        given, signed = headers.get("x-webhook-signature", ""), stamp.encode() + b"." + body
    given = given.removeprefix("sha256=").lower()
    if not given:
        raise refuse("Missing signature")
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), given.encode("utf-8", "replace")):
        raise refuse()
    return expected


def remember(db, trigger_id: int, digest: str) -> None:
    """Dans la transaction du déclenchement : si elle échoue, l'émetteur peut réessayer."""
    now = datetime.now(timezone.utc)
    db.execute(delete(seen).where(seen.c.seen_at < now - RETENTION))
    try:
        db.execute(insert(seen).values(trigger_id=trigger_id, digest=digest, seen_at=now))
    except IntegrityError:
        db.rollback()
        raise refuse("Replayed request", 409) from None
