"""Catálogo ampliable (fabricante, rangos por sensor) y formatos del mensaje MQTT versionados

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-18

F2.4: fabricante y hoja técnica del sensor, y rango físico por (sensor, variable).
F2.5: formatos del mensaje con sus versiones y el formato asignado a cada estación.

``estacion.formato_id`` no lleva clave foránea (SQLite no permite agregarla con
``ALTER TABLE``); la aplicación valida que el formato exista.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

JSONType = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.add_column("sensor_catalogo", sa.Column("fabricante", sa.String(128), nullable=True))
    op.add_column("sensor_catalogo", sa.Column("hoja_tecnica_url", sa.Text, nullable=True))
    op.add_column("sensor_variable", sa.Column("minimo_fisico", sa.Float, nullable=True))
    op.add_column("sensor_variable", sa.Column("maximo_fisico", sa.Float, nullable=True))
    op.add_column("estacion", sa.Column("formato_id", sa.Integer, nullable=True))

    op.create_table(
        "formato_mensaje",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("nombre", sa.String(64), nullable=False, unique=True),
        sa.Column("descripcion", sa.Text, nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("creado_por", sa.Uuid, nullable=True),
    )
    op.create_table(
        "formato_version",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("formato_id", sa.Integer, sa.ForeignKey("formato_mensaje.id"), nullable=False),
        sa.Column("numero", sa.Integer, nullable=False),
        sa.Column("definicion", JSONType, nullable=False),
        sa.Column("vigente_desde", sa.DateTime(timezone=True), nullable=False),
        sa.Column("creado_por", sa.Uuid, nullable=True),
        sa.Column("activa", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.UniqueConstraint("formato_id", "numero", name="uq_formato_version_numero"),
    )
    op.create_index(
        "ix_formato_version_formato_activa", "formato_version", ["formato_id", "activa"]
    )

    # Fabricantes de los sensores iniciales que se deducen del modelo. El de AM2305B
    # no está en la especificación: queda sin definir hasta confirmarlo con la hoja técnica.
    op.execute("UPDATE sensor_catalogo SET fabricante = 'Winsen' WHERE clave = 'winsen'")
    op.execute("UPDATE sensor_catalogo SET fabricante = 'Honeywell' WHERE clave = 'honeywell'")


def downgrade() -> None:
    op.drop_index("ix_formato_version_formato_activa", table_name="formato_version")
    op.drop_table("formato_version")
    op.drop_table("formato_mensaje")
    with op.batch_alter_table("estacion") as batch:
        batch.drop_column("formato_id")
    with op.batch_alter_table("sensor_variable") as batch:
        batch.drop_column("maximo_fisico")
        batch.drop_column("minimo_fisico")
    with op.batch_alter_table("sensor_catalogo") as batch:
        batch.drop_column("hoja_tecnica_url")
        batch.drop_column("fabricante")
