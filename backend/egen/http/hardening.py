# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Taille des requêtes et en-têtes de sécurité : intergiciel ASGI pur (aucun flux mis en tampon)."""

from __future__ import annotations

import os

from starlette.responses import JSONResponse

# Pages qui chargent leurs propres scripts : pas de politique de contenu stricte.
_NO_CSP = ("/docs", "/redoc", "/api/auth/google/callback")


def limit_bytes(content_type: str) -> int:
    upload = content_type.startswith("multipart/")
    name, default = ("EGEN_MAX_UPLOAD_MB", 100) if upload else ("EGEN_MAX_BODY_MB", 10)
    try:
        return max(int(os.getenv(name, "") or default), 1) * 1024 * 1024
    except ValueError:
        return default * 1024 * 1024


def _too_large() -> JSONResponse:
    return JSONResponse({"message": "Requête trop volumineuse.", "status_code": 413}, status_code=413)


class _TooLarge(Exception):
    pass


class HardeningMiddleware:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {k: v.decode("latin-1") for k, v in scope["headers"]}
        limit = limit_bytes(headers.get(b"content-type", ""))
        declared = headers.get(b"content-length", "")
        if declared.isdigit() and int(declared) > limit:
            return await _too_large()(scope, receive, send)
        received, exceeded, started = 0, False, False
        path, secure = scope["path"], scope.get("scheme") == "https"

        async def bounded():
            nonlocal received, exceeded
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:
                    exceeded = True
                    raise _TooLarge
            return message

        async def guarded(message):
            nonlocal started
            if message["type"] == "http.response.start":
                if exceeded:  # une couche interne a transformé l'arrêt en erreur : répondre 413
                    return
                started = True
                extra = [(b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"),
                         (b"referrer-policy", b"no-referrer")]
                if path.startswith(("/api/", "/v1/")):
                    extra.append((b"cache-control", b"no-store"))
                if not path.startswith(_NO_CSP):
                    extra.append((b"content-security-policy", b"default-src 'none'; frame-ancestors 'none'"))
                if secure:
                    extra.append((b"strict-transport-security", b"max-age=31536000"))
                present = {k.lower() for k, _ in message.get("headers", [])}
                message = {**message, "headers": [*message.get("headers", []), *[h for h in extra if h[0] not in present]]}
            elif exceeded and not started:
                return
            await send(message)

        try:
            await self.app(scope, bounded, guarded)
        except Exception:
            if not exceeded or started:
                raise
        if exceeded and not started:
            await _too_large()(scope, receive, send)
