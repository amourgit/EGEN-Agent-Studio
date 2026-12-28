# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Gestion des connecteurs (depuis ``backend/``) :

    python -m egen.connectors register manifeste.json [--enable]
    python -m egen.connectors list
    python -m egen.connectors enable <id> [version]
    python -m egen.connectors disable <id>
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _verify(manifest: Path, samples: Path | None) -> int:
    import asyncio

    from egen.connectors.verify import verify

    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        arguments = json.loads(samples.read_text(encoding="utf-8")) if samples else {}
    except (OSError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    report = asyncio.run(verify(data, arguments))
    for rule, gaps in report.items():
        print(f"{'OK    ' if not gaps else 'ÉCHEC '} {rule}")
        for gap in gaps:
            print(f"         - {gap}")
    return 1 if any(report.values()) else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m egen.connectors", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    register = commands.add_parser("register")
    register.add_argument("manifest", type=Path)
    register.add_argument("--enable", action="store_true")
    commands.add_parser("list")
    check = commands.add_parser("verify", help="conformité au contrat (environnement d'essai : écrit réellement)")
    check.add_argument("manifest", type=Path)
    check.add_argument("--samples", type=Path, help="JSON {outil: arguments}")
    enable = commands.add_parser("enable")
    enable.add_argument("id")
    enable.add_argument("version", nargs="?")
    commands.add_parser("disable").add_argument("id")
    args = parser.parse_args(argv)

    import config  # noqa: F401 - charge `.env` et les secrets avant DATABASE_URL

    if args.command == "verify":
        return _verify(args.manifest, args.samples)
    from sqlalchemy import create_engine
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.pool import NullPool

    from db.database import get_connection_string
    from egen.connectors.registry import ConnectorError, ConnectorRegistry

    registry = ConnectorRegistry(create_engine(get_connection_string(), poolclass=NullPool))
    try:
        if args.command == "list":
            for row in registry.latest():
                print(f"{row['id']}  {row['version']}  {'actif' if row['enabled'] else 'inactif'}  {row['health_status']}")
            return 0
        if args.command == "register":
            row, created = registry.register(json.loads(args.manifest.read_text(encoding="utf-8")), args.enable)
            print(f"{row['id']} {row['version']} {'enregistré' if created else 'déjà présent'}")
        elif args.command == "enable":
            row = registry.set_enabled(args.id, True, args.version)
            print(f"{row['id']} {row['version']} actif")
        else:
            registry.set_enabled(args.id, False)
            print(f"{args.id} désactivé")
    except (ConnectorError, OSError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    except SQLAlchemyError as exc:
        print(f"Erreur de base de données ({type(exc).__name__}) : « migrate » a-t-il été lancé ?", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
