# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Authentification de toutes les routes (T4.3).

Jeton accepté : ``Authorization: Bearer``, ou cookie de session ``egen_session`` (navigateur ; envoyé aussi sur les flux
``EventSource``). Toute route absente de la liste publique exige une identité, y compris une route ajoutée plus tard.
"""

from __future__ import annotations

import logging
import os
import re
import time
from collections import deque
from collections.abc import Mapping
from http.cookies import SimpleCookie
from urllib.parse import urlsplit

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import JSONResponse

from egen.authorization import audit
from egen.authorization.policy import AuthorizationPort, ScopePolicy
from egen.authorization.tools import act_as, release
from egen.config.cors import cors_origins
from egen.config.variables import HARDENED_ENVIRONMENTS
from egen.identity.factory import build_identity
from egen.identity.ports import IdentityError, IdentityPort, Principal

logger = logging.getLogger("egen.identity")

COOKIE = "egen_session"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
PUBLIC: tuple[tuple[frozenset[str], re.Pattern[str]], ...] = tuple(
    (frozenset(methods), re.compile(pattern))
    for methods, pattern in (
        ({"GET", "HEAD"}, r"^/(healthz|readyz|health/?)$"),  # vie du processus, sans détail
        ({"GET", "POST", "DELETE"}, r"^/api/auth/session$"),  # la connexion elle-même
        ({"GET"}, r"^/api/auth/google/callback$"),  # redirection de Google ; protégée par un `state` signé
        ({"POST"}, r"^/api/webhooks/trigger/[0-9]+$"),  # tiers ; la signature HMAC est exigée par la route
    )
)


def is_public(method: str, path: str) -> bool:
    return any(method in methods and pattern.match(path) for methods, pattern in PUBLIC)


class Authenticator:
    """Vérification partagée par l'intergiciel et les routes de session. Se configure à la première utilisation."""

    FAILURES_PER_MINUTE = 20
    MAX_TRACKED = 10_000

    def __init__(self, env: Mapping[str, str] | None = None, identity: IdentityPort | None = None) -> None:
        self._env = env
        self._identity = identity
        self._failures: dict[str, deque[float]] = {}
        self.policy: AuthorizationPort = ScopePolicy()

    @property
    def env(self) -> Mapping[str, str]:
        return os.environ if self._env is None else self._env

    @property
    def enforced(self) -> bool:
        mode = self.env.get("EGEN_AUTH_MODE", "").strip()
        if mode and mode != "none":
            return True  # un mode inconnu refuse tout (voir `verify`)
        return self.env.get("ENVIRONMENT", "development").strip().lower() in HARDENED_ENVIRONMENTS

    def _port(self) -> IdentityPort:
        if self._identity is None:
            from db.database import engine

            self._identity = build_identity(self.env, engine)
        return self._identity

    def authorize(self, principal: Principal, method: str, path: str) -> JSONResponse | None:
        """``None`` : autorisé ; sinon la réponse de refus."""
        decision = self.policy.route(principal, method, path)
        if audit.must_record(decision):
            try:
                audit.record(principal, f"{method} {path}", decision)
            except Exception:  # noqa: BLE001 - une action sensible sans trace n'est pas exécutée
                logger.error("Journal d'audit indisponible : action refusée.", exc_info=True)
                return JSONResponse({"message": "Audit indisponible.", "status_code": 503}, status_code=503)
        if decision.allowed:
            return None
        return JSONResponse(
            {"error": "AuthorizationError", "message": f"La portée « {decision.required} » est requise.", "status_code": 403},
            status_code=403,
        )

    def throttled(self, client: str) -> bool:
        history = self._failures.get(client)
        if not history:
            return False
        while history and history[0] < time.monotonic() - 60:
            history.popleft()
        return len(history) >= self.FAILURES_PER_MINUTE

    async def verify(self, token: str | None, client: str) -> Principal:
        """Lève ``IdentityError``. Les essais avec un jeton faux sont comptés par adresse."""
        if token and self.throttled(client):
            raise IdentityError("trop_d_echecs")
        try:
            return await run_in_threadpool(self._port().authenticate, token)
        except ValueError:
            logger.error("Authentification mal configurée : accès refusé.")
            raise IdentityError("configuration_invalide") from None
        except IdentityError as exc:
            if token:
                if len(self._failures) >= self.MAX_TRACKED:
                    self._failures.clear()
                self._failures.setdefault(client, deque(maxlen=self.FAILURES_PER_MINUTE)).append(time.monotonic())
                logger.warning("Jeton refusé (%s) depuis %s", exc.reason, client)
            raise


def bearer(headers: Headers) -> str | None:
    scheme, _, value = headers.get("authorization", "").partition(" ")
    return value.strip() or None if scheme.lower() == "bearer" else None


def cookie_token(headers: Headers) -> str | None:
    jar = SimpleCookie()
    try:
        jar.load(headers.get("cookie", ""))
    except Exception:  # noqa: BLE001 - cookie illisible : comme absent
        return None
    return jar[COOKIE].value if COOKIE in jar else None


def same_origin(headers: Headers, env: Mapping[str, str]) -> bool:
    """Protection contre les requêtes forgées par un autre site quand l'identité vient du cookie."""
    origin = headers.get("origin")
    if not origin:
        return False
    return urlsplit(origin).netloc == headers.get("host") or origin in cors_origins(env)


class AuthenticationMiddleware:
    """Intergiciel ASGI pur : ne met aucun flux en tampon."""

    def __init__(self, app, authenticator: Authenticator) -> None:
        self.app = app
        self.auth = authenticator

    async def __call__(self, scope, receive, send):
        if scope["type"] not in ("http", "websocket") or not self.auth.enforced:
            return await self.app(scope, receive, send)
        headers = Headers(scope=scope)
        method = scope.get("method", "GET")
        if method == "OPTIONS" and "access-control-request-method" in headers:
            return await self.app(scope, receive, send)  # pré-vérification CORS : aucune action
        public = scope["type"] == "http" and is_public(method, scope["path"])
        token = bearer(headers)
        from_cookie = False
        if token is None:
            token = cookie_token(headers)
            from_cookie = token is not None
        if public and (token is None or scope["path"] == "/api/auth/session"):
            return await self.app(scope, receive, send)
        client = (scope.get("client") or ("inconnu",))[0]
        try:
            if from_cookie and (scope["type"] == "websocket" or method not in SAFE_METHODS):
                if not same_origin(headers, self.auth.env):
                    raise IdentityError("origine_refusee")
            principal = await self.auth.verify(token, client)
        except IdentityError as exc:
            if public:
                return await self.app(scope, receive, send)
            if scope["type"] == "websocket":
                return await send({"type": "websocket.close", "code": 1008})
            status = 429 if exc.reason == "trop_d_echecs" else 403 if exc.reason == "origine_refusee" else 401
            response = JSONResponse(
                {"error": "AuthenticationError", "message": "Authentification requise." if status == 401 else "Accès refusé.",
                 "status_code": status},
                status_code=status,
                headers={"WWW-Authenticate": "Bearer"} if status == 401 else {"Retry-After": "60"} if status == 429 else None,
            )
            return await response(scope, receive, send)
        scope.setdefault("state", {})["principal"] = principal
        if not public:
            refusal = await run_in_threadpool(self.auth.authorize, principal, method if scope["type"] == "http" else "GET", scope["path"])
            if refusal is not None:
                if scope["type"] == "websocket":
                    return await send({"type": "websocket.close", "code": 1008})
                return await refusal(scope, receive, send)
        restriction = act_as(principal)  # les outils lancés par cette requête ont les droits de l'appelant (T4.4)
        try:
            return await self.app(scope, receive, send)
        finally:
            release(restriction)


authenticator = Authenticator()
