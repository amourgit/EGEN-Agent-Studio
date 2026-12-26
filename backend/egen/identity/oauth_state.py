# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Paramètre ``state`` signé et daté pour le retour OAuth : seul un appel authentifié peut en obtenir un (T4.3)."""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import time

LIFETIME_SECONDS = 600
_PROCESS_KEY = secrets.token_bytes(32)


def _sign(payload: str) -> str:
    key = os.getenv("APP_ENCRYPTION_KEY", "").encode() or _PROCESS_KEY
    return hmac.new(key, f"oauth-state:{payload}".encode(), hashlib.sha256).hexdigest()


def new_state() -> str:
    payload = f"{int(time.time()) + LIFETIME_SECONDS}.{secrets.token_urlsafe(16)}"
    return f"{payload}.{_sign(payload)}"


def valid_state(state: str | None) -> bool:
    if not state or len(state) > 200 or state.count(".") != 2:
        return False
    payload, _, signature = state.rpartition(".")
    expires = payload.split(".")[0]
    return hmac.compare_digest(signature.encode(), _sign(payload).encode()) and expires.isdigit() and int(expires) > time.time()
