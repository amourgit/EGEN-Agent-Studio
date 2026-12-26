# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Jetons OIDC/JWT : signature (JWKS), émetteur, audience, expiration, liste blanche d'algorithmes."""

from __future__ import annotations

from typing import Any

import jwt

from egen.identity.ports import IdentityError, Principal

# Uniquement des signatures à clé publique : jamais `none` ni HMAC (confusion de clé).
ALLOWED_ALGORITHMS = ("RS256", "RS384", "RS512", "PS256", "PS384", "PS512", "ES256", "ES384", "ES512")
LEEWAY_SECONDS = 30
MAX_TOKEN_LENGTH = 16 * 1024


class OidcIdentity:
    def __init__(self, issuer: str, audience: str, jwks_url: str, algorithms: tuple[str, ...] = ("RS256",), keys: Any = None):
        if not issuer or not audience or not jwks_url:
            raise ValueError("émetteur, audience et adresse des clés sont obligatoires")
        if not algorithms or set(algorithms) - set(ALLOWED_ALGORITHMS):
            raise ValueError(f"algorithmes autorisés : {', '.join(ALLOWED_ALGORITHMS)}")
        self.issuer, self.audience, self.algorithms = issuer, audience, list(algorithms)
        self._keys = keys or jwt.PyJWKClient(jwks_url, cache_keys=True, lifespan=300, timeout=5)

    def authenticate(self, token: str | None) -> Principal:
        if not token or len(token) > MAX_TOKEN_LENGTH:
            raise IdentityError("jeton_absent_ou_mal_forme")
        try:
            if jwt.get_unverified_header(token).get("alg") not in self.algorithms:
                raise IdentityError("algorithme_interdit")
            key = self._keys.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token, key, algorithms=self.algorithms, audience=self.audience, issuer=self.issuer,
                leeway=LEEWAY_SECONDS, options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except IdentityError:
            raise
        except jwt.ExpiredSignatureError:
            raise IdentityError("jeton_expire") from None
        except jwt.InvalidAudienceError:
            raise IdentityError("mauvaise_audience") from None
        except jwt.InvalidIssuerError:
            raise IdentityError("mauvais_emetteur") from None
        except jwt.InvalidSignatureError:
            raise IdentityError("signature_invalide") from None
        except jwt.PyJWKClientError:
            raise IdentityError("cle_de_signature_introuvable") from None
        except (jwt.PyJWTError, ValueError, TypeError):
            raise IdentityError("jeton_invalide") from None
        subject = claims["sub"]
        if not isinstance(subject, str) or not subject:
            raise IdentityError("jeton_invalide")
        raw = claims.get("scope") or claims.get("scp") or []
        scopes = raw.split() if isinstance(raw, str) else [s for s in raw if isinstance(s, str)]
        return Principal(subject=f"user:{subject}", kind="user", scopes=frozenset(scopes))
