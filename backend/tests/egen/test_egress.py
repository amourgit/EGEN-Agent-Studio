# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Contrôle de sortie (T4.7) : SSRF, redirections, rebinding, IPv6, notations d'adresse, liste blanche."""

from __future__ import annotations

import asyncio
import re
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest

from egen.config import validate
from egen.egress import EgressDenied, EgressPolicy, parse_rule
from egen.egress.client import check_connection_string, egress_client, egress_get

BACKEND = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    "address",
    ["127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254", "100.64.0.1", "0.0.0.0", "224.0.0.1",
     "::1", "::", "fe80::1", "fd00::1", "::ffff:127.0.0.1", "64:ff9b::7f00:1", "2002:7f00:1::"],
)
def test_non_public_addresses_are_refused(address):
    with pytest.raises(EgressDenied):
        EgressPolicy.from_env({}).check("x.test", address, 443)


def test_public_ports_and_public_switch():
    assert EgressPolicy.from_env({}).check("x.test", "93.184.216.34", 443) == "93.184.216.34"
    for env, port in (({}, 22), ({"EGEN_EGRESS_PUBLIC": "false"}, 443)):
        with pytest.raises(EgressDenied):
            EgressPolicy.from_env(env).check("x.test", "93.184.216.34", port)
    assert EgressPolicy.from_env({"EGEN_EGRESS_PUBLIC_PORTS": "22"}).check("x.test", "93.184.216.34", 22)


@pytest.mark.parametrize(
    ("rule", "host", "address", "port", "allowed"),
    [
        ("crm.interne:443", "crm.interne", "10.0.0.5", 443, True),
        ("crm.interne:443", "CRM.interne.", "10.0.0.5", 443, True),
        ("crm.interne:443", "crm.interne", "10.0.0.5", 22, False),
        ("crm.interne:443", "autre.interne", "10.0.0.5", 443, False),
        ("*.interne", "a.b.interne", "10.0.0.5", 80, True),
        ("*.interne", "interne.pirate.test", "10.0.0.5", 80, False),
        ("10.20.0.0/16:5432", "db", "10.20.3.4", 5432, True),
        ("10.20.0.0/16:5432", "db", "10.21.0.1", 5432, False),
        ("[fd00::1]:80", "x", "fd00::1", 80, True),
        ("169.254.0.0/16", "x", "169.254.169.254", 80, False),
        ("metadata.interne", "metadata.interne", "169.254.169.254", 80, False),
        ("169.254.10.1", "x", "169.254.10.1", 80, True),
    ],
)
def test_allow_list(rule, host, address, port, allowed):
    policy = EgressPolicy((parse_rule(rule),), True, frozenset({80, 443}))
    if allowed:
        assert policy.check(host, address, port)
    else:
        with pytest.raises(EgressDenied):
            policy.check(host, address, port)


@pytest.mark.parametrize("entry", ["", "http://a", "a b", "a:0", "a:99999", "a/path", "*", "10.0.0.300", "[::1]x"])
def test_invalid_rules_are_refused_at_startup(entry):
    with pytest.raises(ValueError):
        parse_rule(entry)
    if entry.strip():
        report = validate({"ENVIRONMENT": "development", "EGEN_EGRESS_ALLOW": entry}, strict=True)
        assert any("EGEN_EGRESS_ALLOW" in e for e in report.errors)


class _Server:
    """Serveur local : ``/redirect`` renvoie vers l'adresse de métadonnées."""

    def __enter__(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args) -> None:
                pass

            def do_GET(self) -> None:
                if self.path == "/redirect":
                    self.send_response(302)
                    self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"ok")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self.server.server_address[1]

    def __exit__(self, *args):
        self.server.shutdown()


async def _get(url: str, **kwargs) -> str:
    async with egress_client(timeout=5, **kwargs) as client:
        return (await client.get(url)).text


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "127.1", "2130706433", "0x7f000001", "[::1]", "[::ffff:127.0.0.1]"])
def test_alternative_notations_cannot_reach_loopback(monkeypatch, host):
    monkeypatch.delenv("EGEN_EGRESS_ALLOW", raising=False)
    with _Server() as port:
        with pytest.raises(httpx.RequestError, match="blocked"):
            asyncio.run(_get(f"http://{host}:{port}/"))
        with pytest.raises(Exception, match="blocked"):
            egress_get(f"http://{host}:{port}/")


def test_listed_internal_destination_and_redirect(monkeypatch):
    with _Server() as port:
        monkeypatch.setenv("EGEN_EGRESS_ALLOW", f"127.0.0.1:{port}")
        assert asyncio.run(_get(f"http://127.0.0.1:{port}/")) == "ok"
        assert egress_get(f"http://127.0.0.1:{port}/") == (200, b"ok")
        with pytest.raises(httpx.RequestError, match="blocked"):
            asyncio.run(_get(f"http://127.0.0.1:{port}/redirect", follow_redirects=True))


def test_dns_answer_is_checked_at_connection_time(monkeypatch):
    """Rebinding : un nom public qui répond une adresse privée est refusé ; aucune seconde résolution n'a lieu."""
    calls = []

    async def resolve(host, port, **kwargs):
        calls.append(host)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port))]

    monkeypatch.setattr("anyio.getaddrinfo", resolve)
    with pytest.raises(httpx.RequestError, match="blocked"):
        asyncio.run(_get("http://rebind.test/"))
    assert calls == ["rebind.test"]


@pytest.mark.parametrize(
    "dsn",
    ["postgresql://u:p@127.0.0.1:5432/x", "mongodb://93.184.216.34:443,127.0.0.1:27017/x", "host=127.0.0.1 dbname=x",
     "postgresql://u@93.184.216.34:443/x?host=127.0.0.1"],
)
def test_database_connection_strings(monkeypatch, dsn):
    monkeypatch.delenv("EGEN_EGRESS_ALLOW", raising=False)
    with pytest.raises(EgressDenied):
        asyncio.run(check_connection_string(dsn, 5432))


# Fichiers autorisés à créer leur propre client HTTP : adresses fixes ou fixées par un administrateur.
DIRECT_HTTP_ALLOWED = {
    "tools/public_http.py", "egen/egress/client.py", "services/oauth_service.py", "services/model_server_discovery.py",
    "services/local_model_service.py", "api/models/local.py",
    # Texte de code généré pour l'export : jamais exécuté par le serveur.
    "core/codegen/generators/tools.py", "core/codegen/generators/custom_tools.py",
}


def test_no_uncontrolled_http_call_appears():
    pattern = re.compile(r"\b(httpx\.(AsyncClient|Client|get|post|put|patch|delete|request|stream)|requests\.(get|post|put|patch|delete|request|Session)|aiohttp\.ClientSession|urlopen)\(")
    found = set()
    for path in BACKEND.rglob("*.py"):
        relative = path.relative_to(BACKEND).as_posix()
        if relative.split("/")[0] in ("tests", "scripts") or relative.startswith("egen/bootstrap/healthcheck"):
            continue
        if pattern.search(path.read_text(encoding="utf-8")):
            found.add(relative)
    assert found - DIRECT_HTTP_ALLOWED == set()
