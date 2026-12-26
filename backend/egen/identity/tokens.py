# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Jetons de service : ``egen_<aléatoire>``, stockés **hachés**, montrés une seule fois.

Le jeton porte 256 bits d'aléa : une empreinte SHA-256 suffit (une fonction lente ne sert qu'aux mots de passe devinables).
"""

from __future__ import annotations

import hashlib
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, DateTime, MetaData, String, Table, Text, insert, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from egen.identity.ports import IdentityError, Principal

PREFIX = "egen_"
SCOPE = re.compile(r"^[a-z][a-z0-9_.:-]{0,63}$")
LAST_USED_RESOLUTION = timedelta(minutes=1)  # évite une écriture à chaque requête

# Métadonnées propres : la table est créée par la chaîne de migrations du fork, pas par `create_all` de l'amont.
metadata = MetaData()
api_tokens = Table(
    "egen_api_tokens",
    metadata,
    Column("id", String(36), primary_key=True),
    Column("name", String(100), nullable=False),
    Column("token_hash", String(64), nullable=False, unique=True),
    Column("hint", String(12), nullable=False),
    Column("scopes", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
    Column("revoked_at", DateTime(timezone=True)),
    Column("last_used_at", DateTime(timezone=True)),
)


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ServiceTokens:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def create(self, name: str, scopes: list[str], ttl_days: int = 90) -> tuple[str, str]:
        """Retourne ``(identifiant, jeton)``. Le jeton n'est retrouvable nulle part ensuite."""
        name = name.strip()
        if not 1 <= len(name) <= 100:
            raise ValueError("le nom doit compter de 1 à 100 caractères")
        if not scopes or any(not SCOPE.match(s) for s in scopes):
            raise ValueError("au moins une portée valide est requise (minuscules, chiffres, « _ . : - »)")
        if not 1 <= ttl_days <= 365:
            raise ValueError("la durée de vie va de 1 à 365 jours")
        token = PREFIX + secrets.token_urlsafe(32)
        identifier = str(uuid.uuid4())
        now = _now()
        with self.engine.begin() as connection:
            connection.execute(insert(api_tokens).values(
                id=identifier, name=name, token_hash=_digest(token), hint=token[:10],
                scopes=" ".join(sorted(set(scopes))), created_at=now, expires_at=now + timedelta(days=ttl_days),
            ))
        return identifier, token

    def list(self) -> list[dict]:
        columns = [c for c in api_tokens.c if c.name != "token_hash"]
        with self.engine.connect() as connection:
            return [dict(r._mapping) for r in connection.execute(select(*columns).order_by(api_tokens.c.created_at))]

    def revoke(self, identifier: str) -> bool:
        with self.engine.begin() as connection:
            result = connection.execute(update(api_tokens).where(
                api_tokens.c.id == identifier, api_tokens.c.revoked_at.is_(None)).values(revoked_at=_now()))
        return result.rowcount == 1

    def rotate(self, identifier: str, ttl_days: int = 90, overlap_hours: int = 0) -> tuple[str, str]:
        """Nouveau jeton avec le même nom et les mêmes portées ; l'ancien expire après ``overlap_hours``."""
        with self.engine.connect() as connection:
            row = connection.execute(select(api_tokens).where(api_tokens.c.id == identifier)).first()
        if row is None or row.revoked_at is not None or row.expires_at <= _now():
            raise ValueError("jeton inconnu, révoqué ou expiré")
        if not 0 <= overlap_hours <= 168:
            raise ValueError("le recouvrement va de 0 à 168 heures")
        created = self.create(row.name, row.scopes.split(), ttl_days)
        with self.engine.begin() as connection:
            values = {"expires_at": min(row.expires_at, _now() + timedelta(hours=overlap_hours))}
            if overlap_hours == 0:
                values["revoked_at"] = _now()
            connection.execute(update(api_tokens).where(api_tokens.c.id == identifier).values(**values))
        return created

    def authenticate(self, token: str | None) -> Principal:
        if not token or not token.startswith(PREFIX) or len(token) > 200:
            raise IdentityError("jeton_absent_ou_mal_forme")
        try:
            with self.engine.begin() as connection:
                row = connection.execute(select(api_tokens).where(api_tokens.c.token_hash == _digest(token))).first()
                if row is None:
                    raise IdentityError("jeton_inconnu")
                now = _now()
                if row.revoked_at is not None:
                    raise IdentityError("jeton_revoque")
                if row.expires_at <= now:
                    raise IdentityError("jeton_expire")
                if row.last_used_at is None or now - row.last_used_at >= LAST_USED_RESOLUTION:
                    connection.execute(update(api_tokens).where(api_tokens.c.id == row.id).values(last_used_at=now))
        except SQLAlchemyError:
            raise IdentityError("verification_impossible") from None  # jamais d'accès si la base ne répond pas
        return Principal(subject=f"service:{row.name}", kind="service", scopes=frozenset(row.scopes.split()), token_id=row.id)
