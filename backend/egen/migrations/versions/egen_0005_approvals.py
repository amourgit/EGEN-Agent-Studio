# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Demandes d'approbation (T4.6)."""

from alembic import op
import sqlalchemy as sa

revision = "egen_0005"
down_revision = "egen_0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "egen_approvals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("request_key", sa.String(64), nullable=False, index=True),
        sa.Column("run_id", sa.String(200), nullable=False),
        sa.Column("tool", sa.String(200), nullable=False),
        sa.Column("risk", sa.String(12), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
        sa.Column("requested_by", sa.String(200), nullable=False),
        sa.Column("state", sa.String(10), nullable=False, index=True),
        sa.Column("decided_by", sa.String(200)),
        sa.Column("reason", sa.String(2000)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("egen_approvals")
