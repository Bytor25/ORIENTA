"""Administradores, sesiones, credenciales de estación y datos de administración de estaciones

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-18

F2.3: dirección y auditoría de las estaciones, cuentas de administrador y sesiones
(el mínimo de F3.4 que necesita la administración), credenciales de estación y
el administrador involucrado en las alertas por acción.

Las columnas ``creada_por``, ``eliminada_por`` y ``administrador_id`` no llevan
clave foránea: el identificador del administrador se conserva aunque su cuenta
se anonimice (``RN-20``).
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

ADMIN_STATES = ("New", "Active", "Deleted")


def upgrade() -> None:
    op.create_table(
        "administrador",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("nombre", sa.String(128), nullable=False),
        sa.Column("correo", sa.String(254), nullable=False, unique=True),
        sa.Column("hash_contrasena", sa.Text, nullable=False),
        sa.Column("hash_contrasena_anterior", sa.Text, nullable=True),
        sa.Column("estado", sa.String(16), nullable=False, server_default="New"),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("activado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("eliminado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("eliminado_por", sa.Uuid, nullable=True),
        sa.CheckConstraint(
            "estado IN ('" + "','".join(ADMIN_STATES) + "')", name="ck_administrador_estado"
        ),
    )
    op.create_table(
        "sesion",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("administrador_id", sa.Uuid, sa.ForeignKey("administrador.id"), nullable=False),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ultima_actividad_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revocada_en", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sesion_administrador", "sesion", ["administrador_id"])
    op.create_table(
        "credencial_estacion",
        sa.Column("estacion_id", sa.Integer, sa.ForeignKey("estacion.id"), primary_key=True),
        sa.Column("usuario_broker", sa.String(64), nullable=False, unique=True),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("regenerada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revocada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sincronizada_con_broker", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.add_column("estacion", sa.Column("direccion", sa.Text, nullable=True))
    op.add_column("estacion", sa.Column("creada_por", sa.Uuid, nullable=True))
    op.add_column("estacion", sa.Column("eliminada_por", sa.Uuid, nullable=True))
    op.add_column("alerta", sa.Column("administrador_id", sa.Uuid, nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("alerta") as batch:
        batch.drop_column("administrador_id")
    with op.batch_alter_table("estacion") as batch:
        batch.drop_column("eliminada_por")
        batch.drop_column("creada_por")
        batch.drop_column("direccion")
    op.drop_table("credencial_estacion")
    op.drop_index("ix_sesion_administrador", table_name="sesion")
    op.drop_table("sesion")
    op.drop_table("administrador")
