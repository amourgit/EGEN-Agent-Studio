# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Valeurs propres à l'installation, dont le sel de chiffrement (T4.9)."""

import secrets

from alembic import op
import sqlalchemy as sa

revision = "egen_0006"
down_revision = "egen_0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    table = op.create_table(
        "egen_installation",
        sa.Column("key", sa.String(60), primary_key=True),
        sa.Column("value", sa.String(200), nullable=False),
    )
    op.bulk_insert(table, [{"key": "encryption_salt", "value": secrets.token_hex(16)}])


def downgrade() -> None:
    # Les valeurs chiffrées avec ce sel deviendraient illisibles.
    op.drop_table("egen_installation")
