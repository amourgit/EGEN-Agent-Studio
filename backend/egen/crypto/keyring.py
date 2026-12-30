# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Trousseau : chiffre avec la clé actuelle (sel de l'installation), déchiffre aussi avec les précédentes.

``APP_ENCRYPTION_KEYS_OLD`` : anciennes clés séparées par des virgules, le temps d'une rotation.
"""

from __future__ import annotations

import base64
import logging
import os

from cryptography.fernet import Fernet, MultiFernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

logger = logging.getLogger("egen.crypto")

LEGACY_SALT = b"langconfig_salt"  # sel commun à toutes les installations de l'amont
_derived: dict[tuple[str, bytes], Fernet] = {}


def derive(key: str, salt: bytes) -> Fernet:
    cached = _derived.get((key, salt))
    if cached is None:
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100000)
        cached = _derived[(key, salt)] = Fernet(base64.urlsafe_b64encode(kdf.derive(key.encode())))
    return cached


def installation_salt() -> bytes | None:
    """``None`` : la base n'a pas encore été migrée. Base injoignable : l'erreur remonte (jamais de sel au hasard)."""
    from db.database import engine

    try:
        with engine.connect() as connection:
            value = connection.execute(text("SELECT value FROM egen_installation WHERE key = 'encryption_salt'")).scalar()
    except ProgrammingError:
        return None
    return bytes.fromhex(value) if value else None


def build(current: str, salt: bytes | None = None) -> MultiFernet:
    old = [k.strip() for k in os.getenv("APP_ENCRYPTION_KEYS_OLD", "").split(",") if k.strip()]
    salts = [salt, LEGACY_SALT] if salt else [LEGACY_SALT]
    return MultiFernet([derive(key, s) for key in [current, *old] for s in salts])
