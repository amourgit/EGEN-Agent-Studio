# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Lecture de l'état du schéma : compare les révisions de la base à celles du code, pour les **deux** chaînes."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import inspect
from sqlalchemy.engine import Connection

BACKEND = Path(__file__).resolve().parents[2]


class SchemaState(str, Enum):
    EMPTY = "empty"  # aucune table de l'application : installation neuve
    CURRENT = "current"
    OUTDATED = "outdated"  # révision connue mais en retard : `migrate`
    UNKNOWN = "unknown"  # révision inconnue de ce code (base plus récente) : ne rien toucher
    UNVERSIONED = "unversioned"  # tables présentes sans révision : intervention humaine


@dataclass(frozen=True)
class Chain:
    name: str
    script_location: Path
    version_table: str

    def config(self) -> Config:
        config = Config()
        config.set_main_option("script_location", str(self.script_location))
        return config

    def scripts(self) -> ScriptDirectory:
        return ScriptDirectory.from_config(self.config())

    def current(self, connection: Connection) -> tuple[str, ...]:
        context = MigrationContext.configure(connection, opts={"version_table": self.version_table})
        return tuple(context.get_current_heads())


UPSTREAM = Chain("amont", BACKEND / "alembic", "alembic_version")
EGEN = Chain("egen", BACKEND / "egen" / "migrations", "alembic_version_egen")


@dataclass(frozen=True)
class SchemaStatus:
    state: SchemaState
    details: str


def application_tables() -> set[str]:
    import models  # noqa: F401 - enregistre toutes les tables
    from db.database import Base

    return set(Base.metadata.tables)


def inspect_schema(connection: Connection) -> SchemaStatus:
    present = set(inspect(connection).get_table_names()) & application_tables()
    upstream = UPSTREAM.current(connection)
    egen = EGEN.current(connection)
    found = f"amont : {', '.join(upstream) or 'aucune'} ; egen : {', '.join(egen) or 'aucune'}"

    if not present and not upstream and not egen:
        return SchemaStatus(SchemaState.EMPTY, "base vide")
    if not upstream or not present:
        return SchemaStatus(SchemaState.UNVERSIONED, f"tables ou révisions incohérentes ({len(present)} table(s) ; {found})")

    behind = False
    for chain, current in ((UPSTREAM, upstream), (EGEN, egen)):
        scripts = chain.scripts()
        known = {script.revision for script in scripts.walk_revisions()}
        if set(current) - known:
            return SchemaStatus(SchemaState.UNKNOWN, f"révision {chain.name} inconnue de ce code ({found})")
        behind = behind or set(current) != set(scripts.get_heads())
    if behind:
        expected = f"amont : {', '.join(UPSTREAM.scripts().get_heads())} ; egen : {', '.join(EGEN.scripts().get_heads())}"
        return SchemaStatus(SchemaState.OUTDATED, f"trouvé {found} ; attendu {expected}")
    return SchemaStatus(SchemaState.CURRENT, found)
