"""Generación de archivos de descarga

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-19

F3.3: ``descarga`` (tarea y estado de cada generación) y ``descarga_acceso`` (límite por IP).
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "descarga",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("ip_hash", sa.String(64), nullable=False),
        sa.Column("estado", sa.String(16), nullable=False),
        sa.Column("formato", sa.String(4), nullable=False),
        sa.Column("filtros", sa.JSON, nullable=False),
        sa.Column("filas_total", sa.Integer, nullable=True),
        sa.Column("filas_escritas", sa.Integer, nullable=False, server_default="0"),
        sa.Column("progreso", sa.SmallInteger, nullable=False, server_default="0"),
        sa.Column("cancelar_solicitada", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("tamano_bytes", sa.BigInteger, nullable=True),
        sa.Column("ruta", sa.Text, nullable=True),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "estado IN ('Validating','Generating','Generated','Error','Canceled')",
            name="ck_descarga_estado",
        ),
    )
    op.create_index("ix_descarga_ip", "descarga", ["ip_hash", "creado_en"])
    op.create_table(
        "descarga_acceso",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("ip_hash", sa.String(64), nullable=False),
        sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_descarga_acceso", "descarga_acceso", ["tipo", "ip_hash", "ocurrido_en"])


def downgrade() -> None:
    op.drop_index("ix_descarga_acceso", table_name="descarga_acceso")
    op.drop_table("descarga_acceso")
    op.drop_index("ix_descarga_ip", table_name="descarga")
    op.drop_table("descarga")
