# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Appel d'un outil de connecteur : enveloppe (T6.3), résilience (T6.4), simulation (T6.5).

Règle centrale : **seul un outil déclaré idempotent est relancé**, avec la même clé d'idempotence.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import random
import time
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import jsonschema

from egen.authorization.tools import current_principal
from egen.connectors import context

logger = logging.getLogger("egen.connectors")

RESPONSE = json.loads((Path(__file__).parent / "schemas/reponse-v1.schema.json").read_text(encoding="utf-8"))
ATTEMPTS = 3
BACKOFF = 0.5
BREAKER_THRESHOLD = 5
BREAKER_OPEN_SECONDS = 30.0


@dataclass(frozen=True)
class ToolPolicy:
    idempotent: bool = False
    supports_dry_run: bool = False
    timeout: float = 30
    per_minute: int | None = None
    read_only: bool = False  # ne modifie rien : appelé aussi en simulation


class CallFailed(Exception):
    """Échec présenté à l'agent : ce qui s'est passé et ce qu'il peut faire."""

    def __init__(self, code: str, message: str, category: str, retryable: bool = False) -> None:
        super().__init__(f"[{category}/{code}] {message}")
        self.code, self.category, self.retryable = code, category, retryable


class Breaker:
    """Fermé → ouvert après des pannes consécutives → un essai de reprise → fermé ou ouvert."""

    def __init__(self) -> None:
        self.failures, self.opened_at, self.probing = 0, 0.0, False

    def allow(self) -> bool:
        if self.failures < BREAKER_THRESHOLD:
            return True
        if self.probing or time.monotonic() - self.opened_at < BREAKER_OPEN_SECONDS:
            return False
        self.probing = True
        return True

    def success(self) -> None:
        self.failures, self.probing = 0, False

    def failure(self) -> None:
        self.failures, self.opened_at, self.probing = self.failures + 1, time.monotonic(), False


breakers: dict[str, Breaker] = {}
_rates: dict[str, deque[float]] = {}


def idempotency_key(run_id: str, tool: str, call_id: str | None, arguments: dict[str, Any]) -> str:
    """Stable pour un même appel d'outil (y compris rejoué par le moteur) ; unique si l'appel n'a pas d'identifiant."""
    if not call_id:
        return str(uuid.uuid4())
    material = json.dumps([run_id, tool, call_id, arguments], sort_keys=True, default=str)
    return hashlib.sha256(material.encode()).hexdigest()


def envelope(run_id: str, scope: str, key: str, deadline: float) -> dict[str, str]:
    principal = current_principal()
    limit = datetime.now(timezone.utc) + timedelta(seconds=deadline)
    ascii_only = lambda v: v.encode("ascii", "replace").decode()[:200].replace("\r", " ").replace("\n", " ")  # noqa: E731
    return {
        "traceparent": context.traceparent(),
        "Idempotency-Key": key,
        "X-Egen-Run-Id": ascii_only(run_id),
        "X-Egen-Actor": ascii_only(principal.subject if principal else "system"),
        "X-Egen-Scope": ascii_only(scope),
        "X-Egen-Dry-Run": "true" if context.dry_run.get() else "false",
        "X-Egen-Deadline": limit.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def interpret(text: str) -> str:
    """Réponse normalisée du contrat → texte pour l'agent, ou ``CallFailed``."""
    try:
        body = json.loads(text)
        jsonschema.validate(body, RESPONSE)
    except (ValueError, jsonschema.ValidationError):
        raise CallFailed("invalid_response", "The connector answered outside its contract.", "server") from None
    if body["status"] == "error":
        error = body["error"]
        raise CallFailed(error["code"], error["message"], error["category"], error["retryable"])
    return json.dumps({k: v for k, v in body.items() if k != "status"}, ensure_ascii=False)


async def invoke(connector: str, tool: str, policy: ToolPolicy, arguments: dict[str, Any], send, *,
                 run_id: str, scope: str, call_id: str | None) -> str:
    """``send(headers, deadline)`` envoie une fois et retourne le texte, ou lève ``TimeoutError``/``ConnectionError``."""
    if context.dry_run.get() and not policy.supports_dry_run and not policy.read_only:
        if os.getenv("EGEN_DRY_RUN_UNSUPPORTED", "block").strip().lower() == "simulate":
            return json.dumps({"dry_run": True, "data": None, "note": "Not sent: this tool cannot simulate."})
        raise CallFailed("dry_run_unsupported", "This tool cannot be simulated and was not called.", "client")
    if policy.per_minute:
        history = _rates.setdefault(f"{connector}/{tool}", deque())
        while history and history[0] < time.monotonic() - 60:
            history.popleft()
        if len(history) >= policy.per_minute:
            raise CallFailed("rate_limited", "Call rate limit reached; wait before trying again.", "rate_limited", True)
        history.append(time.monotonic())

    breaker = breakers.setdefault(connector, Breaker())
    key = idempotency_key(run_id, f"{connector}.{tool}", call_id, arguments)
    attempts = ATTEMPTS if policy.idempotent else 1
    for attempt in range(1, attempts + 1):
        if not breaker.allow():
            raise CallFailed("circuit_open", f"Connector '{connector}' is failing; calls are suspended for a while.",
                             "unavailable")
        try:
            result = interpret(await send(envelope(run_id, scope, key, policy.timeout), policy.timeout))
        except CallFailed as error:
            failure = error
            breaker.failure() if error.category in ("server", "unavailable") else breaker.success()
        except (TimeoutError, ConnectionError) as exc:
            breaker.failure()
            unknown = "" if policy.idempotent else " The action may or may not have happened: check before retrying."
            code = "timeout" if isinstance(exc, TimeoutError) else "unavailable"
            failure = CallFailed(code, f"{exc}.{unknown}", "unavailable", policy.idempotent)
        except asyncio.CancelledError:
            breaker.probing = False
            raise
        else:
            breaker.success()
            return result
        if attempt == attempts or not failure.retryable or not policy.idempotent:
            raise failure
        logger.info("Connecteur %s.%s : relance %d/%d après %s", connector, tool, attempt, attempts - 1, failure.code)
        await asyncio.sleep(random.uniform(0, BACKOFF * 2**attempt))
    raise AssertionError("inaccessible")
