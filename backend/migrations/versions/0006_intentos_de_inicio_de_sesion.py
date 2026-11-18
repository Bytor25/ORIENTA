"""Intentos fallidos de inicio de sesión

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-18

RQ-05: límite de intentos por cuenta y por IP con bloqueo progresivo. La clave es un
SHA-256 (del correo normalizado o de la IP): la tabla no guarda correos ni IP en claro.
"""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "intento_login",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("tipo", sa.String(8), nullable=False),
        sa.Column("clave", sa.String(64), nullable=False),
        sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("tipo IN ('cuenta','ip')", name="ck_intento_login_tipo"),
    )
    op.create_index("ix_intento_login_clave", "intento_login", ["tipo", "clave", "ocurrido_en"])


def downgrade() -> None:
    op.drop_index("ix_intento_login_clave", table_name="intento_login")
    op.drop_table("intento_login")
