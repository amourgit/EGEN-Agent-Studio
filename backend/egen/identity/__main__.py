# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Gestion des jetons de service (depuis ``backend/``) :

    python -m egen.identity create --name ci --scopes admin [--ttl-days 90]
    python -m egen.identity list
    python -m egen.identity rotate <id> [--overlap-hours 24]
    python -m egen.identity revoke <id>

Le jeton est écrit **une seule fois**, sur la sortie standard ; les messages vont sur la sortie d'erreur.
"""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m egen.identity", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create")
    create.add_argument("--name", required=True)
    create.add_argument("--scopes", required=True, help="read, execute, write, approve, admin ou portées /v1 (runs:create…), séparées par des virgules")
    create.add_argument("--ttl-days", type=int, default=90)
    commands.add_parser("list")
    rotate = commands.add_parser("rotate")
    rotate.add_argument("id")
    rotate.add_argument("--ttl-days", type=int, default=90)
    rotate.add_argument("--overlap-hours", type=int, default=0)
    revoke = commands.add_parser("revoke")
    revoke.add_argument("id")
    args = parser.parse_args(argv)

    import config  # noqa: F401 - charge `.env` et les secrets avant DATABASE_URL
    from sqlalchemy import create_engine
    from sqlalchemy.exc import SQLAlchemyError
    from sqlalchemy.pool import NullPool

    from db.database import get_connection_string
    from egen.identity.tokens import ServiceTokens

    tokens = ServiceTokens(create_engine(get_connection_string(), poolclass=NullPool))
    try:
        if args.command == "list":
            for row in tokens.list():
                state = "révoqué" if row["revoked_at"] else f"expire le {row['expires_at']:%Y-%m-%d %H:%M}"
                print(f"{row['id']}  {row['hint']}…  {row['name']}  [{row['scopes']}]  {state}")
        elif args.command == "revoke":
            if not tokens.revoke(args.id):
                print("Erreur : jeton inconnu ou déjà révoqué.", file=sys.stderr)
                return 1
            print("Jeton révoqué.", file=sys.stderr)
        else:
            if args.command == "create":
                from egen.authorization.policy import SCOPES, V1_SCOPES

                scopes = [s.strip() for s in args.scopes.split(",") if s.strip()]
                if set(scopes) - set(SCOPES + V1_SCOPES):
                    raise ValueError(f"portées connues : {', '.join(SCOPES + V1_SCOPES)}")
                identifier, token = tokens.create(args.name, scopes, args.ttl_days)
            else:
                identifier, token = tokens.rotate(args.id, args.ttl_days, args.overlap_hours)
            print(f"Jeton {identifier} créé. Le conserver maintenant : il ne sera plus affiché.", file=sys.stderr)
            print(token)
    except ValueError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    except SQLAlchemyError as exc:
        print(f"Erreur de base de données ({type(exc).__name__}) : vérifier que « migrate » a été lancé.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
