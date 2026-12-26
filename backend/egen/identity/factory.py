# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Choix de l'adaptateur selon ``EGEN_AUTH_MODE``."""

from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy.engine import Engine

from egen.identity.oidc import OidcIdentity
from egen.identity.ports import IdentityPort, Principal
from egen.identity.tokens import PREFIX, ServiceTokens

MODES = ("tokens", "oidc", "tokens+oidc", "none")


class DevelopmentIdentity:
    """Aucune vérification : réservé à ``ENVIRONMENT=development``."""

    def authenticate(self, token: str | None) -> Principal:
        return Principal(subject="development", kind="development", scopes=frozenset({"admin"}))


class _TokensOrOidc:
    def __init__(self, tokens: ServiceTokens, oidc: OidcIdentity) -> None:
        self.tokens, self.oidc = tokens, oidc

    def authenticate(self, token: str | None) -> Principal:
        adapter = self.tokens if token and token.startswith(PREFIX) else self.oidc
        return adapter.authenticate(token)


def build_identity(env: Mapping[str, str], engine: Engine) -> IdentityPort:
    mode = env.get("EGEN_AUTH_MODE", "").strip()
    if mode not in MODES:
        raise ValueError(f"EGEN_AUTH_MODE doit valoir : {', '.join(MODES)}")
    if mode == "none":
        if env.get("ENVIRONMENT", "").strip().lower() != "development":
            raise ValueError("EGEN_AUTH_MODE=none n'est permis qu'avec ENVIRONMENT=development")
        return DevelopmentIdentity()
    if mode == "tokens":
        return ServiceTokens(engine)
    algorithms = tuple(a.strip() for a in env.get("EGEN_OIDC_ALGORITHMS", "RS256").split(",") if a.strip())
    oidc = OidcIdentity(
        env.get("EGEN_OIDC_ISSUER", ""), env.get("EGEN_OIDC_AUDIENCE", ""), env.get("EGEN_OIDC_JWKS_URL", ""), algorithms
    )
    return oidc if mode == "oidc" else _TokensOrOidc(ServiceTokens(engine), oidc)
