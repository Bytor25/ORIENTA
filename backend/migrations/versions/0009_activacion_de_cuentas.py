"""Activación de cuentas

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-25

V-36: ``token_recuperacion`` gana la columna ``tipo`` para distinguir los enlaces de activación de los
de recuperación de contraseña (``RF-353``).
"""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "token_recuperacion",
        sa.Column("tipo", sa.String(16), nullable=False, server_default="recuperacion"),
    )


def downgrade() -> None:
    with op.batch_alter_table("token_recuperacion") as batch:
        batch.drop_column("tipo")
