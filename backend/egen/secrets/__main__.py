# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Génération des secrets à l'installation : ``python -m egen.secrets generate --dir /chemin`` (depuis ``backend/``).

N'écrase jamais un fichier existant et n'affiche jamais une valeur.
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys
from pathlib import Path
from urllib.parse import quote

from cryptography.fernet import Fernet

from egen.secrets.providers import SecretError, read_secret_file


def _create(path: Path, value: str) -> bool:
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(value + "\n")
    return True


def generate(directory: Path, host: str, port: int, user: str, database: str) -> dict[str, bool]:
    """Crée les fichiers manquants. Retourne ``{nom: créé}``."""
    directory = directory.resolve()
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    _create(directory / ".gitignore", "*")  # un secret ne doit jamais être commité
    result = {
        "app_encryption_key": _create(directory / "app_encryption_key", Fernet.generate_key().decode()),
        "postgres_password": _create(directory / "postgres_password", secrets.token_urlsafe(32)),
    }
    # Construite depuis le mot de passe réellement présent, pour que les deux fichiers restent cohérents.
    password = read_secret_file("POSTGRES_PASSWORD", str(directory / "postgres_password"))
    url = f"postgresql://{quote(user, safe='')}:{quote(password, safe='')}@{host}:{port}/{quote(database, safe='')}"
    result["database_url"] = _create(directory / "database_url", url)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m egen.secrets", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("generate", help="crée les secrets manquants")
    command.add_argument("--dir", required=True, type=Path)
    command.add_argument("--db-host", default="postgres")
    command.add_argument("--db-port", type=int, default=5432)
    command.add_argument("--db-user", default="langconfig")
    command.add_argument("--db-name", default="langconfig")
    args = parser.parse_args(argv)
    try:
        result = generate(args.dir, args.db_host, args.db_port, args.db_user, args.db_name)
    except (OSError, SecretError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2
    for name, created in result.items():
        print(f"{'créé     ' if created else 'conservé '} {args.dir.resolve() / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
