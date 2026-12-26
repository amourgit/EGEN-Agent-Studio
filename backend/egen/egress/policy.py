# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Politique de destinations des appels sortants (T4.7).

* public : autorisé sur les ports ``EGEN_EGRESS_PUBLIC_PORTS`` (sauf ``EGEN_EGRESS_PUBLIC=false``) ;
* privé, local, réservé : refusé sauf destination inscrite dans ``EGEN_EGRESS_ALLOW`` ;
* lien local (métadonnées des hébergeurs), multidiffusion, adresse nulle : refusés, sauf adresse exacte inscrite.

La décision porte sur l'adresse **résolue**, au moment de la connexion.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv6Address, ip_address, ip_network

DEFAULT_PUBLIC_PORTS = "80,443,8080,8443"
_TRANSLATION_NETWORKS = (ip_network("64:ff9b::/96"), ip_network("64:ff9b:1::/48"))


class EgressDenied(Exception):
    pass


@dataclass(frozen=True)
class Rule:
    host: str | None  # nom exact ou « *.domaine »
    network: object | None  # IPv4Network / IPv6Network
    port: int | None

    def matches(self, host: str, address, port: int) -> bool:
        if self.port is not None and self.port != port:
            return False
        if self.network is not None:
            return address.version == self.network.version and address in self.network
        if self.host.startswith("*."):
            return host.endswith(self.host[1:])
        return host == self.host


def parse_rule(entry: str) -> Rule:
    """``nom``, ``nom:port``, ``*.domaine``, ``10.0.0.0/8``, ``10.0.0.5:5432``, ``[fd00::1]:80``, ``fd00::/8``."""
    text, port = entry.strip().lower(), None
    if text.startswith("["):
        host, _, rest = text[1:].partition("]")
        if rest:
            if not rest.startswith(":"):
                raise ValueError(entry)
            port = int(rest[1:])
    elif text.count(":") == 1:
        host, _, raw = text.partition(":")
        port = int(raw)
    else:
        host = text
    if port is not None and not 0 < port < 65536:
        raise ValueError(entry)
    try:
        return Rule(None, ip_network(host, strict=False), port)
    except ValueError:
        name = host[2:] if host.startswith("*.") else host
        labels = name.split(".")
        if not name or name.replace(".", "").isdigit() or any(
            not label or not label.replace("-", "").replace("_", "").isalnum() for label in labels
        ):
            raise ValueError(entry) from None
        return Rule(host, None, port)


def is_public(address: IPv4Address | IPv6Address) -> bool:
    if address.version == 6:
        if address.ipv4_mapped:
            return is_public(address.ipv4_mapped)
        if address.sixtofour or address.teredo or any(address in n for n in _TRANSLATION_NETWORKS):
            return False  # ces mécanismes peuvent cacher une cible IPv4 privée
    return address.is_global and not (
        address.is_multicast or address.is_reserved or address.is_loopback or address.is_link_local
        or address.is_unspecified
    )


class EgressPolicy:
    def __init__(self, rules: tuple[Rule, ...] = (), public: bool = True, public_ports: frozenset[int] = frozenset()):
        self.rules, self.public, self.public_ports = rules, public, public_ports

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "EgressPolicy":
        """Une valeur invalide est ignorée ici (donc rien de plus n'est autorisé) et signalée au démarrage."""
        env = os.environ if env is None else env
        rules, ports = [], set()
        for entry in env.get("EGEN_EGRESS_ALLOW", "").split(","):
            if entry.strip():
                try:
                    rules.append(parse_rule(entry))
                except ValueError:
                    pass
        for raw in (env.get("EGEN_EGRESS_PUBLIC_PORTS", "").strip() or DEFAULT_PUBLIC_PORTS).split(","):
            if raw.strip().isdigit():
                ports.add(int(raw))
        public = env.get("EGEN_EGRESS_PUBLIC", "").strip().lower() not in ("false", "0", "no", "off")
        return cls(tuple(rules), public, frozenset(ports))

    def check(self, host: str, resolved: str, port: int) -> str:
        """Retourne l'adresse à laquelle se connecter, ou lève ``EgressDenied``."""
        if "%" in resolved or "%" in host:
            raise EgressDenied("adresse avec zone interdite")
        try:
            address = ip_address(resolved)
        except ValueError:
            raise EgressDenied("adresse résolue invalide") from None
        if isinstance(address, IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        name = host.strip("[]").rstrip(".").lower()
        if address.is_link_local or address.is_multicast or address.is_unspecified:
            exact = any(
                r.network is not None and r.network.num_addresses == 1 and r.matches(name, address, port)
                for r in self.rules
            )
            if not exact:
                raise EgressDenied("destination interdite (lien local, multidiffusion ou adresse nulle)")
            return str(address)
        if any(r.matches(name, address, port) for r in self.rules):
            return str(address)
        if not is_public(address):
            raise EgressDenied("destination is not a public address (absente de EGEN_EGRESS_ALLOW)")
        if not self.public:
            raise EgressDenied("sorties publiques désactivées (EGEN_EGRESS_PUBLIC=false)")
        if port not in self.public_ports:
            raise EgressDenied(f"port {port} non autorisé vers une destination publique")
        return str(address)
