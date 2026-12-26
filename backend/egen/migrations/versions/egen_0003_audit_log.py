# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Journal des décisions d'autorisation (T4.4)."""

from alembic import op
import sqlalchemy as sa

revision = "egen_0003"
down_revision = "egen_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "egen_audit_log",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("token_id", sa.String(36)),
        sa.Column("action", sa.String(400), nullable=False),
        sa.Column("required", sa.String(20), nullable=False),
        sa.Column("allowed", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(40), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("egen_audit_log")
