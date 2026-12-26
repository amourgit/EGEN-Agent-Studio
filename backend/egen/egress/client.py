# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Clients HTTP soumis à la politique de sortie. Redirections, rebinding DNS : vérifiés à chaque connexion."""

from __future__ import annotations

import asyncio
import socket
from typing import Any
from urllib.parse import urlsplit

import httpcore
import httpx

from egen.egress.policy import EgressDenied, EgressPolicy
from tools.public_http import OutboundHTTPBlocked, PublicHTTPTransport


def egress_client(timeout: float | None = 30, **kwargs: Any) -> httpx.AsyncClient:
    """Remplace ``httpx.AsyncClient`` pour tout appel dont l'adresse peut venir d'un utilisateur ou d'un agent.

    Les variables de proxy du système sont ignorées : un proxy résoudrait la destination à la place du contrôle.
    """
    return httpx.AsyncClient(transport=PublicHTTPTransport(), timeout=timeout, trust_env=False, **kwargs)


class _SyncBackend(httpcore.NetworkBackend):
    def __init__(self) -> None:
        self._backend = httpcore.SyncBackend()
        self._policy = EgressPolicy.from_env()

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        try:
            answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
            addresses = [self._policy.check(host, a[4][0], port) for a in answers]
        except (OSError, EgressDenied) as exc:
            raise httpcore.ConnectError(f"Outbound HTTP blocked: {exc}") from None
        return self._backend.connect_tcp(
            addresses[0], port, timeout=timeout, local_address=local_address, socket_options=socket_options
        )

    def connect_unix_socket(self, *args, **kwargs):
        raise httpcore.ConnectError("Outbound HTTP blocked: Unix sockets are not allowed")

    def sleep(self, seconds):
        self._backend.sleep(seconds)


def egress_get(url: str, timeout: float = 10, max_bytes: int = 20 * 1024 * 1024) -> tuple[int, bytes]:
    """``GET`` synchrone contrôlé (sans redirection), taille bornée. Retourne ``(statut, contenu)``."""
    if urlsplit(url).scheme not in ("http", "https"):
        raise OutboundHTTPBlocked("Outbound HTTP blocked: invalid URL or scheme")
    with httpcore.ConnectionPool(ssl_context=httpcore.default_ssl_context(), network_backend=_SyncBackend()) as pool:
        with pool.stream("GET", url, extensions={"timeout": dict.fromkeys(("connect", "read", "write", "pool"), timeout)}) as response:
            body = bytearray()
            for chunk in response.iter_stream():
                body += chunk
                if len(body) > max_bytes:
                    raise OutboundHTTPBlocked("Outbound HTTP blocked: response too large")
            return response.status, bytes(body)


async def check_connection_string(connection_string: str, default_port: int) -> None:
    """Destinations d'une chaîne de connexion (bases de données), vérifiées avant de se connecter.

    Le pilote résout ensuite lui-même le nom : protection moins forte que pour HTTP (pas d'épinglage).
    """
    parts = urlsplit(connection_string)
    if not parts.scheme or not parts.netloc:
        raise EgressDenied("chaîne de connexion attendue sous forme d'URL (schéma://hôte:port/base)")
    if parts.query and any(k in parts.query.lower() for k in ("host=", "unix_socket")):
        raise EgressDenied("hôte défini dans les paramètres : interdit")
    policy = EgressPolicy.from_env()
    for location in parts.netloc.rsplit("@", 1)[-1].split(","):
        one = urlsplit("//" + location)
        host, port = one.hostname, one.port or default_port
        if not host:
            raise EgressDenied("hôte absent")
        try:
            answers = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except OSError:
            raise EgressDenied("résolution DNS impossible") from None
        for answer in answers:
            policy.check(host, answer[4][0], port)
