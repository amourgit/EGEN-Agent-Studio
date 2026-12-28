# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Registre des connecteurs (T6.2)."""

from alembic import op
import sqlalchemy as sa

revision = "egen_0004"
down_revision = "egen_0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "egen_connectors",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("manifest", sa.JSON(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("health_status", sa.String(10), nullable=False),
        sa.Column("health_checked_at", sa.DateTime(timezone=True)),
    )
    # Une seule version active par connecteur, garantie par la base.
    op.create_index("egen_connectors_one_active", "egen_connectors", ["id"], unique=True,
                    postgresql_where=sa.text("enabled"))


def downgrade() -> None:
    op.drop_table("egen_connectors")
