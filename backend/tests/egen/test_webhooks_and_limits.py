# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Webhooks entrants (T4.12) et limites HTTP (T4.13)."""

from __future__ import annotations

import hashlib
import hmac
import time

import pytest
from fastapi import FastAPI, HTTPException, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from egen.http.hardening import HardeningMiddleware
from egen.webhooks.security import metadata, remember, verify

SECRET, BODY = "secret-du-declencheur", b'{"a": 1}'


def _headers(secret=SECRET, body=BODY, stamp: int | None = None) -> dict[str, str]:
    stamp = int(time.time()) if stamp is None else stamp
    signature = hmac.new(secret.encode(), f"{stamp}.".encode() + body, hashlib.sha256).hexdigest()
    return {"x-webhook-timestamp": str(stamp), "x-webhook-signature": f"sha256={signature}"}


def test_valid_signature():
    assert verify(_headers(), BODY, SECRET, "egen")


@pytest.mark.parametrize(
    ("headers", "body", "secret", "detail"),
    [
        ({}, BODY, SECRET, "Missing timestamp"),
        (_headers(stamp=int(time.time()) - 301), BODY, SECRET, "Expired"),
        (_headers(stamp=int(time.time()) + 7200), BODY, SECRET, "Expired"),
        (_headers(secret="secret-d-un-autre-declencheur"), BODY, SECRET, "Invalid"),
        (_headers(), b'{"a": 2}', SECRET, "Invalid"),
        ({"x-webhook-timestamp": str(int(time.time()))}, BODY, SECRET, "Missing signature"),
        (_headers(secret=""), BODY, "", "Authentication"),
        (_headers(), BODY, None, "Authentication"),
    ],
)
def test_refusals(headers, body, secret, detail):
    with pytest.raises(HTTPException, match=detail):
        verify(headers, body, secret, "egen")


def test_github_scheme_only_when_declared():
    signature = "sha256=" + hmac.new(SECRET.encode(), BODY, hashlib.sha256).hexdigest()
    assert verify({"x-hub-signature-256": signature}, BODY, SECRET, "github")
    with pytest.raises(HTTPException):
        verify({"x-hub-signature-256": signature}, BODY, SECRET, "egen")


def test_replay_is_refused_per_trigger():
    engine = create_engine("sqlite://")
    metadata.create_all(engine)
    with Session(engine) as db:
        remember(db, 1, "abc")
        db.commit()
        remember(db, 2, "abc")
        db.commit()
        with pytest.raises(HTTPException) as error:
            remember(db, 1, "abc")
        assert error.value.status_code == 409


def _app() -> TestClient:
    app = FastAPI()

    @app.post("/api/echo")
    async def echo(request: Request):
        return {"size": len(await request.body())}

    app.add_middleware(HardeningMiddleware)
    return TestClient(app, base_url="https://testserver")


def test_request_size_is_limited(monkeypatch):
    monkeypatch.setenv("EGEN_MAX_BODY_MB", "1")
    client = _app()
    assert client.post("/api/echo", content=b"x" * 1000).json() == {"size": 1000}
    assert client.post("/api/echo", content=b"x" * (1024 * 1024 + 1)).status_code == 413
    chunks = (b"x" * 600_000 for _ in range(3))  # sans Content-Length
    assert client.post("/api/echo", content=chunks).status_code == 413
    upload = client.post("/api/echo", files={"f": ("a", b"x" * (2 * 1024 * 1024))})
    assert upload.status_code == 200  # limite propre aux envois de fichiers


def test_security_headers():
    headers = _app().post("/api/echo").headers
    assert headers["x-content-type-options"] == "nosniff" and headers["x-frame-options"] == "DENY"
    assert headers["cache-control"] == "no-store" and "default-src 'none'" in headers["content-security-policy"]
    assert headers["strict-transport-security"].startswith("max-age")
