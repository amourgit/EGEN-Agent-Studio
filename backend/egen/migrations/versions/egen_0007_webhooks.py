# Copyright (c) 2026 CIVITAS. Tous droits réservés.
#
# Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
# à LangConfig (MIT) dont le projet est dérivé.
"""Secret de webhook chiffré (colonne élargie) et empreintes anti-rejeu (T4.12).

Élargit une colonne de l'amont : c'est la seule façon d'y ranger une valeur chiffrée.
"""

from alembic import op
import sqlalchemy as sa

revision = "egen_0007"
down_revision = "egen_0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("workflow_triggers", "webhook_secret", type_=sa.Text(), existing_nullable=True)
    op.create_table(
        "egen_webhook_seen",
        sa.Column("trigger_id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("digest", sa.String(64), primary_key=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("egen_webhook_seen")
