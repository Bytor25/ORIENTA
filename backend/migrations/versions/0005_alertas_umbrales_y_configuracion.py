"""Alertas por umbral, marca de vista por administrador, umbrales y configuración

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-18

F2.6: ``alerta`` guarda sensor y variable (alertas por umbral); ``alerta_vista`` es la
marca de vista individual; ``umbral`` y ``configuracion`` son lo mínimo de V-15 que
necesitan las alertas y el monitor de desconexión.
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("alerta", sa.Column("sensor_id", sa.SmallInteger, nullable=True))
    op.add_column("alerta", sa.Column("variable_id", sa.SmallInteger, nullable=True))
    op.create_table(
        "alerta_vista",
        sa.Column(
            "alerta_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("alerta.id"),
            primary_key=True,
        ),
        sa.Column("administrador_id", sa.Uuid, primary_key=True),
        sa.Column("vista_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "umbral",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("variable_id", sa.SmallInteger, sa.ForeignKey("variable.id"), nullable=False),
        sa.Column("estacion_id", sa.Integer, sa.ForeignKey("estacion.id"), nullable=True),
        sa.Column("advertencia", sa.Float, nullable=False),
        sa.Column("critico", sa.Float, nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actualizado_por", sa.Uuid, nullable=True),
        sa.CheckConstraint("advertencia < critico", name="ck_umbral_orden"),
    )
    op.create_index("ix_umbral_variable_estacion", "umbral", ["variable_id", "estacion_id"])
    op.create_table(
        "configuracion",
        sa.Column("clave", sa.String(64), primary_key=True),
        sa.Column("valor", sa.String(256), nullable=False),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actualizado_por", sa.Uuid, nullable=True),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_table("configuracion")
    op.drop_index("ix_umbral_variable_estacion", table_name="umbral")
    op.drop_table("umbral")
    op.drop_table("alerta_vista")
    with op.batch_alter_table("alerta") as batch:
        batch.drop_column("variable_id")
        batch.drop_column("sensor_id")
