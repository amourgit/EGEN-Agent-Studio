# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Environnement Alembic des objets propres au fork (ADR-024), table de version ``alembic_version_egen``.

Utilisé par ``python -m egen.bootstrap migrate``, qui fournit la connexion.
"""

from alembic import context

VERSION_TABLE = "alembic_version_egen"

connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=None, version_table=VERSION_TABLE)
with context.begin_transaction():
    context.run_migrations()
