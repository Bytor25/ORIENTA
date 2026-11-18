"""Recuperación de contraseña y cuentas eliminadas sin contraseña

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-19

F3.4/F3.5: ``token_recuperacion`` guarda solo el hash de cada enlace; ``hash_contrasena`` pasa a
admitir NULL porque una cuenta eliminada conserva el ID pero pierde la contraseña (RN-20).
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "token_recuperacion",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("administrador_id", sa.Uuid, sa.ForeignKey("administrador.id"), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidado_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_token_recuperacion_admin", "token_recuperacion", ["administrador_id", "creado_en"]
    )
    with op.batch_alter_table(
        "administrador"
    ) as batch:  # batch: SQLite no altera columnas directamente
        batch.alter_column("hash_contrasena", existing_type=sa.Text, nullable=True)


def downgrade() -> None:
    with op.batch_alter_table("administrador") as batch:
        batch.alter_column("hash_contrasena", existing_type=sa.Text, nullable=False)
    op.drop_index("ix_token_recuperacion_admin", table_name="token_recuperacion")
    op.drop_table("token_recuperacion")
