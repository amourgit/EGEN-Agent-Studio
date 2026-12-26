# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""``IdentityPort`` : transforme un jeton en identité, ou refuse (T4.1)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


class IdentityError(Exception):
    """Jeton refusé. ``reason`` est un code court, journalisable, qui ne contient jamais le jeton."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Principal:
    subject: str
    kind: str  # "service", "user" ou "development"
    scopes: frozenset[str]
    token_id: str | None = None


class IdentityPort(Protocol):
    def authenticate(self, token: str | None) -> Principal: ...
