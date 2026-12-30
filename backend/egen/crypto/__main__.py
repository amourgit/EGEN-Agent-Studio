# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Rechiffre tous les secrets enregistrés avec la clé actuelle : ``python -m egen.crypto rotate [--check]``.

Tout ou rien : si une seule valeur ne peut pas être déchiffrée, rien n'est modifié.
"""

from __future__ import annotations

import argparse
import sys


def rotate(session, fernet, apply: bool) -> tuple[int, list[str]]:
    """``(valeurs rechiffrées, emplacements illisibles)``."""
    from cryptography.fernet import InvalidToken
    from sqlalchemy import text
    from sqlalchemy.orm.attributes import flag_modified

    from models.local_model import LocalModel
    from models.oauth_token import OAuthToken
    from models.settings import Settings

    count, unreadable = 0, []

    def turn(value: str | None, where: str) -> str | None:
        nonlocal count
        if not value or not value.startswith("gAAAAA"):
            return value
        try:
            new = fernet.rotate(value.encode()).decode()
        except InvalidToken:
            unreadable.append(where)
            return value
        count += 1
        return new

    for settings in session.query(Settings).all():
        settings.api_keys = {k: turn(v, f"settings.api_keys.{k}") for k, v in (settings.api_keys or {}).items()}
        flag_modified(settings, "api_keys")
        settings.local_api_key = turn(settings.local_api_key, "settings.local_api_key")
        settings.model_servers = [
            {**server, "api_key": turn(server.get("api_key"), f"model_server.{server.get('name')}")}
            for server in (settings.model_servers or [])
        ]
        flag_modified(settings, "model_servers")
    for model in session.query(LocalModel).all():
        model.api_key = turn(model.api_key, f"local_model.{model.id}")
    for token in session.query(OAuthToken).all():
        token.access_token = turn(token.access_token, f"oauth.{token.id}.access")
        token.refresh_token = turn(token.refresh_token, f"oauth.{token.id}.refresh")
    # Secrets de webhook : lus en brut ; une ancienne valeur en clair est chiffrée au passage.
    for row in session.execute(text("SELECT id, webhook_secret FROM workflow_triggers WHERE webhook_secret IS NOT NULL")).all():
        raw = row.webhook_secret
        new = turn(raw, f"trigger.{row.id}") if raw.startswith("gAAAAA") else fernet.encrypt(raw.encode()).decode()
        count += 0 if raw.startswith("gAAAAA") else 1
        session.execute(text("UPDATE workflow_triggers SET webhook_secret = :v WHERE id = :i"), {"v": new, "i": row.id})
    if apply and not unreadable:
        session.commit()
    else:
        session.rollback()
    return count, unreadable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m egen.crypto", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("rotate").add_argument("--check", action="store_true", help="vérifier sans rien écrire")
    args = parser.parse_args(argv)

    import config  # noqa: F401 - charge `.env` et les secrets
    from db.database import SessionLocal
    from services.encryption import encryption_service

    session = SessionLocal()
    try:
        count, unreadable = rotate(session, encryption_service.keyring(), apply=not args.check)
    finally:
        session.close()
    if unreadable:
        print(f"Erreur : {len(unreadable)} valeur(s) illisible(s), rien n'a été modifié : {', '.join(unreadable)}.\n"
              "Ajouter l'ancienne clé à APP_ENCRYPTION_KEYS_OLD.", file=sys.stderr)
        return 1
    print(f"{count} valeur(s) {'lisibles' if args.check else 'rechiffrées avec la clé actuelle'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
