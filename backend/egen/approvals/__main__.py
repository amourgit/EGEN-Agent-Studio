# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Décider en ligne de commande : ``python -m egen.approvals list | approve <id> | reject <id> [--reason …]``."""

from __future__ import annotations

import argparse
import json
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m egen.approvals", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    for name in ("approve", "reject"):
        command = commands.add_parser(name)
        command.add_argument("id")
        command.add_argument("--reason")
    args = parser.parse_args(argv)

    import config  # noqa: F401
    from sqlalchemy import create_engine
    from sqlalchemy.pool import NullPool

    from db.database import get_connection_string
    from egen.approvals.store import ApprovalStore

    store = ApprovalStore(create_engine(get_connection_string(), poolclass=NullPool))
    if args.command == "list":
        for row in store.list("pending"):
            print(f"{row['id']}  {row['risk']:11}  {row['tool']}  par {row['requested_by']}  "
                  f"{json.dumps(row['arguments'], ensure_ascii=False)}")
        return 0
    if not store.decide(args.id, args.command == "approve", "cli", args.reason):
        print("Erreur : demande inconnue, déjà décidée ou expirée.", file=sys.stderr)
        return 1
    print("Décision enregistrée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
