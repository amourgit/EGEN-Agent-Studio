# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Connexion du navigateur : échange un jeton contre un cookie ``HttpOnly`` (T4.3)."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from egen.identity.http import COOKIE, Authenticator, authenticator, bearer, cookie_token, same_origin
from egen.identity.ports import IdentityError

MAX_AGE = 8 * 3600


def build_router(auth: Authenticator = authenticator) -> APIRouter:
    router = APIRouter(prefix="/api/auth/session", tags=["auth"])

    def client(request: Request) -> str:
        return request.client.host if request.client else "inconnu"

    @router.get("")
    async def current(request: Request):
        if not auth.enforced:
            return {"required": False, "authenticated": True, "subject": "development"}
        token = bearer(request.headers) or cookie_token(request.headers)
        try:
            principal = await auth.verify(token, client(request))
        except IdentityError:
            return {"required": True, "authenticated": False, "subject": None}
        return {"required": True, "authenticated": True, "subject": principal.subject}

    @router.post("", status_code=204)
    async def open_session(request: Request):
        # Sans en-tête d'origine (client hors navigateur) : permis, le jeton est fourni explicitement.
        if request.headers.get("origin") and not same_origin(request.headers, auth.env):
            return JSONResponse({"message": "Origine refusée."}, status_code=403)
        token = bearer(request.headers)
        try:
            await auth.verify(token, client(request))
        except IdentityError as exc:
            status = 429 if exc.reason == "trop_d_echecs" else 401
            return JSONResponse({"message": "Jeton refusé."}, status_code=status)
        response = Response(status_code=204)
        response.set_cookie(
            COOKIE, token, max_age=MAX_AGE, path="/api", httponly=True, samesite="strict",
            secure=request.url.scheme == "https",
        )
        return response

    @router.delete("", status_code=204)
    async def close_session():
        response = Response(status_code=204)
        response.delete_cookie(COOKIE, path="/api")
        return response

    return router
