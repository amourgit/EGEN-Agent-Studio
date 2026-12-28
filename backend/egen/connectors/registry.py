# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Registre : versions immuables, une seule version active par connecteur, compatibilité SemVer."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import jsonschema
from sqlalchemy import JSON, Boolean, Column, DateTime, MetaData, String, Table, insert, select, text, update
from sqlalchemy.engine import Engine

from egen.sandbox.profile import hardened

SCHEMA = json.loads((Path(__file__).parent / "schemas/manifeste-v1.schema.json").read_text(encoding="utf-8"))
RISKS = ("read", "write", "destructive")

metadata = MetaData()
connectors = Table(
    "egen_connectors",
    metadata,
    Column("id", String(40), primary_key=True),
    Column("version", String(40), primary_key=True),
    Column("manifest", JSON, nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("health_status", String(10), nullable=False),
    Column("health_checked_at", DateTime(timezone=True)),
)


class ConnectorError(Exception):
    def __init__(self, code: str, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.code, self.status = code, status


def _version(value: str) -> tuple[int, int, int]:
    return tuple(int(part) for part in value.split("."))


def validate_manifest(manifest: Any) -> None:
    errors = sorted(jsonschema.Draft202012Validator(SCHEMA).iter_errors(manifest), key=lambda e: list(e.path))
    if errors:
        where = ".".join(str(p) for p in errors[0].path) or "manifeste"
        # Le message de la bibliothèque recopie la valeur refusée : seul l'emplacement est renvoyé.
        raise ConnectorError("invalid_manifest", f"Manifeste non conforme à « {where} » ({errors[0].validator}).")
    info, tools = manifest["connector"], manifest["tools"]
    for url in (info["endpoint"], info["health"]):
        parts = urlsplit(url)
        if not parts.hostname or parts.username or parts.password:
            raise ConnectorError("invalid_manifest", "Adresse invalide dans le manifeste.")
        if hardened() and parts.scheme != "https":
            raise ConnectorError("insecure_endpoint", "https est obligatoire hors développement.")
    names = [t["name"] for t in tools]
    if len(set(names)) != len(names):
        raise ConnectorError("invalid_manifest", "Deux outils portent le même nom.")
    if any(len(f"mcp__{info['id']}__{name}") > 64 for name in names):
        raise ConnectorError("invalid_manifest", "Nom complet d'outil de plus de 64 caractères.")
    for tool in tools:
        try:
            jsonschema.Draft202012Validator.check_schema(tool["input_schema"])
        except jsonschema.SchemaError:
            raise ConnectorError("invalid_manifest", f"Schéma d'entrée invalide pour « {tool['name']} ».") from None


def breaking_changes(old: dict, new: dict) -> list[str]:
    """Ruptures qui imposent une version majeure (contrat §1)."""
    after = {t["name"]: t for t in new["tools"]}
    found = []
    for tool in old["tools"]:
        name = tool["name"]
        if name not in after:
            found.append(f"outil retiré : {name}")
            continue
        required = set(after[name]["input_schema"].get("required", [])) - set(tool["input_schema"].get("required", []))
        if required:
            found.append(f"{name} : paramètre(s) devenu(s) obligatoire(s) {', '.join(sorted(required))}")
        if RISKS.index(after[name]["risk"]) > RISKS.index(tool["risk"]):
            found.append(f"{name} : risque élevé")
    return found


class ConnectorRegistry:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def _rows(self, connection, identifier: str | None = None):
        query = select(connectors)
        if identifier:
            query = query.where(connectors.c.id == identifier)
        return [dict(r._mapping) for r in connection.execute(query)]

    def register(self, manifest: dict, enabled: bool = False) -> tuple[dict, bool]:
        """``(connecteur, créé)``. Rejouer le même manifeste est sans effet."""
        validate_manifest(manifest)
        identifier, version = manifest["connector"]["id"], manifest["connector"]["version"]
        with self.engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"connector:{identifier}"})
            existing = self._rows(connection, identifier)
            same = next((r for r in existing if r["version"] == version), None)
            if same:
                if same["manifest"] != manifest:
                    raise ConnectorError("version_exists", "Cette version existe avec un autre contenu.", 409)
                if enabled:
                    self._activate(connection, identifier, version)
                    same["enabled"] = True
                return same, False
            if existing:
                latest = max(existing, key=lambda r: _version(r["version"]))
                if _version(version) < _version(latest["version"]):
                    raise ConnectorError("version_too_old", f"La version doit dépasser {latest['version']}.", 409)
                broken = breaking_changes(latest["manifest"], manifest)
                if broken and _version(version)[0] == _version(latest["version"])[0]:
                    raise ConnectorError("major_version_required", f"Version majeure requise : {'; '.join(broken)}.", 409)
            connection.execute(insert(connectors).values(
                id=identifier, version=version, manifest=manifest, enabled=False,
                created_at=datetime.now(timezone.utc), health_status="unknown",
            ))
            if enabled:
                self._activate(connection, identifier, version)
            return next(r for r in self._rows(connection, identifier) if r["version"] == version), True

    def _activate(self, connection, identifier: str, version: str) -> None:
        connection.execute(update(connectors).where(connectors.c.id == identifier).values(enabled=False))
        connection.execute(update(connectors).where(
            connectors.c.id == identifier, connectors.c.version == version).values(enabled=True))

    def set_enabled(self, identifier: str, enabled: bool, version: str | None = None) -> dict:
        with self.engine.begin() as connection:
            connection.execute(text("SELECT pg_advisory_xact_lock(hashtext(:k))"), {"k": f"connector:{identifier}"})
            rows = self._rows(connection, identifier)
            if not rows or (version and version not in {r["version"] for r in rows}):
                raise ConnectorError("not_found", "Connecteur ou version inconnu.", 404)
            current = next((r for r in rows if r["enabled"]), None)
            target = version or (current or max(rows, key=lambda r: _version(r["version"])))["version"]
            if enabled:
                self._activate(connection, identifier, target)
            else:
                connection.execute(update(connectors).where(connectors.c.id == identifier).values(enabled=False))
            return next(r for r in self._rows(connection, identifier) if r["version"] == target)

    def latest(self) -> list[dict]:
        """Une ligne par connecteur : la version active, sinon la plus haute."""
        with self.engine.connect() as connection:
            rows = self._rows(connection)
        chosen: dict[str, dict] = {}
        for row in sorted(rows, key=lambda r: (r["enabled"], _version(r["version"]))):
            chosen[row["id"]] = row
        return [chosen[k] for k in sorted(chosen)]

    def get(self, identifier: str) -> dict:
        found = next((r for r in self.latest() if r["id"] == identifier), None)
        if found is None:
            raise ConnectorError("not_found", "Connecteur inconnu.", 404)
        return found

    def active(self) -> dict[str, dict]:
        with self.engine.connect() as connection:
            rows = connection.execute(select(connectors).where(connectors.c.enabled.is_(True)))
            return {r.id: r.manifest for r in rows}

    def set_health(self, identifier: str, version: str, status: str) -> datetime:
        now = datetime.now(timezone.utc)
        with self.engine.begin() as connection:
            connection.execute(update(connectors).where(
                connectors.c.id == identifier, connectors.c.version == version
            ).values(health_status=status, health_checked_at=now))
        return now


def default_registry() -> ConnectorRegistry:
    from db.database import engine

    return ConnectorRegistry(engine)
