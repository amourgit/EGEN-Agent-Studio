# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Connecteur de référence du contrat ``egen.connector/v1`` : un petit carnet de fiches, en mémoire.

Lancer : ``REFERENCE_TOKEN=... python connector.py --port 9000``. À copier pour écrire un vrai connecteur, en remplaçant
le dictionnaire par votre application et la mémoire des clés d'idempotence par un stockage durable.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import uvicorn
from mcp.server.fastmcp import Context, FastMCP
from starlette.responses import JSONResponse

MANIFEST = json.loads((Path(__file__).parent / "manifest.json").read_text(encoding="utf-8"))
VERSION = MANIFEST["connector"]["version"]
PAGE = 2

items: dict[str, str] = {}
replies: dict[str, str] = {}  # clé d'idempotence -> réponse déjà donnée

mcp = FastMCP("reference", stateless_http=True)


def ok(data, **extra) -> str:
    return json.dumps({"status": "ok", "data": data, **extra})


def error(code: str, message: str, category: str = "client", retryable: bool = False) -> str:
    return json.dumps({"status": "error", "error": {"code": code, "message": message, "category": category,
                                                    "retryable": retryable}})


def _headers(ctx: Context):
    return ctx.request_context.request.headers


def _expired(ctx: Context) -> bool:
    deadline = _headers(ctx).get("x-egen-deadline")
    return bool(deadline) and datetime.fromisoformat(deadline.replace("Z", "+00:00")) < datetime.now(timezone.utc)


def _once(ctx: Context, action) -> str:
    """Même clé, même réponse : l'effet n'a lieu qu'une fois."""
    if _expired(ctx):
        return error("deadline_exceeded", "Deadline passed; nothing was done.")
    if _headers(ctx).get("x-egen-dry-run") == "true":
        return action(apply=False)
    key = _headers(ctx).get("idempotency-key")
    if key and key in replies:
        return replies[key]
    reply = action(apply=True)
    if key:
        replies[key] = reply
    return reply


@mcp.tool()
def list_items(cursor: str = "") -> str:
    """Liste les fiches, par pages."""
    names = sorted(n for n in items if n > cursor)
    page = names[:PAGE]
    return ok([{"name": n, "note": items[n]} for n in page], next_cursor=page[-1] if len(names) > PAGE else None)


@mcp.tool()
def create_item(name: str, ctx: Context, note: str = "") -> str:
    """Crée une fiche."""

    def action(apply: bool) -> str:
        if name in items:
            return error("already_exists", "An item with this name exists.", "conflict")
        if apply:
            items[name] = note
        return ok({"name": name}, dry_run=not apply)

    return _once(ctx, action)


@mcp.tool()
def delete_item(name: str, ctx: Context) -> str:
    """Supprime une fiche."""

    def action(apply: bool) -> str:
        if name not in items:
            return error("not_found", "No item with this name.")
        if apply:
            del items[name]
        return ok({"name": name}, dry_run=not apply)

    return _once(ctx, action)


def build_app():
    inner = mcp.streamable_http_app()
    token = os.environ["REFERENCE_TOKEN"]

    async def app(scope, receive, send):
        if scope["type"] == "http":
            if scope["path"] == "/health":
                return await JSONResponse({"status": "healthy", "version": VERSION})(scope, receive, send)
            given = dict(scope["headers"]).get(b"authorization", b"")
            if not hmac.compare_digest(given, f"Bearer {token}".encode()):
                return await JSONResponse({"error": "unauthorized"}, status_code=401)(scope, receive, send)
        return await inner(scope, receive, send)

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=9000)
    args = parser.parse_args()
    uvicorn.run(build_app(), host=args.host, port=args.port, log_level="warning")
