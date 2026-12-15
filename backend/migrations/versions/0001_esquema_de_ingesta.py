"""Esquema de la ingesta: catálogo, estaciones, lecturas, recepciones, rechazos y alertas

Revision ID: 0001
Revises:
Create Date: 2026-11-18

Las tablas son las de ``app/db/tables.py``. Lo propio de PostgreSQL con
TimescaleDB (hypertables, compresión y agregados continuos) está al final y se
omite en otros motores (por ejemplo, SQLite en las pruebas).

La compresión y los agregados continuos son de la licencia de TimescaleDB
(*Community*). Con la edición Apache, la de varios PostgreSQL administrados, se
crean las hypertables y lo demás se omite. Probado en TimescaleDB 2.x local con
las dos ediciones; falta medirlo con volumen real (SPK-03).
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

JSONType = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
STATION_STATES = ("NoData", "Active", "Warning", "Error", "Inactive", "Hidden", "Deleted")
SENSOR_STATES = ("Ok", "Warning", "Offline")


def upgrade() -> None:
    op.create_table(
        "variable",
        sa.Column(
            "id",
            sa.SmallInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("clave", sa.String(32), nullable=False, unique=True),
        sa.Column("nombre", sa.String(64), nullable=False),
        sa.Column("simbolo", sa.String(16), nullable=False),
        sa.Column("unidad", sa.String(16), nullable=False),
        sa.Column("minimo_fisico", sa.Float, nullable=True),
        sa.Column("maximo_fisico", sa.Float, nullable=True),
        sa.Column("valor_centinela", sa.Float, nullable=True),
    )
    op.create_table(
        "sensor_catalogo",
        sa.Column(
            "id",
            sa.SmallInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("clave", sa.String(32), nullable=False, unique=True),
        sa.Column("nombre_corto", sa.String(64), nullable=False),
        sa.Column("modelo", sa.String(128), nullable=False),
        sa.Column("activo", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "sensor_variable",
        sa.Column(
            "sensor_id", sa.SmallInteger, sa.ForeignKey("sensor_catalogo.id"), primary_key=True
        ),
        sa.Column("variable_id", sa.SmallInteger, sa.ForeignKey("variable.id"), primary_key=True),
    )
    op.create_table(
        "estacion",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("codigo", sa.String(32), nullable=False, unique=True),
        sa.Column("nombre", sa.String(128), nullable=False),
        sa.Column("descripcion", sa.Text, nullable=True),
        sa.Column("latitud", sa.Numeric(9, 6), nullable=True),
        sa.Column("longitud", sa.Numeric(9, 6), nullable=True),
        sa.Column("estado", sa.String(16), nullable=False, server_default="NoData"),
        sa.Column("nivel_alerta", sa.String(16), nullable=False, server_default="Ninguno"),
        sa.Column("primer_mensaje_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_mensaje_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "creada_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("eliminada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("motivo_eliminacion", sa.Text, nullable=True),
        sa.Column("version", sa.Integer, nullable=False, server_default="1"),
        sa.CheckConstraint(
            "estado IN ('" + "','".join(STATION_STATES) + "')", name="ck_estacion_estado"
        ),
    )
    op.create_table(
        "estacion_sensor",
        sa.Column("estacion_id", sa.Integer, sa.ForeignKey("estacion.id"), primary_key=True),
        sa.Column(
            "sensor_id", sa.SmallInteger, sa.ForeignKey("sensor_catalogo.id"), primary_key=True
        ),
        sa.Column("estado", sa.String(16), nullable=False, server_default="Offline"),
        sa.Column("ultimo_dato_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "asignado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("retirado_en", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "estado IN ('" + "','".join(SENSOR_STATES) + "')", name="ck_estacion_sensor_estado"
        ),
    )
    op.create_table(
        "lectura",
        sa.Column("tiempo", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("estacion_id", sa.Integer, primary_key=True),
        sa.Column("sensor_id", sa.SmallInteger, primary_key=True),
        sa.Column("variable_id", sa.SmallInteger, primary_key=True),
        sa.Column("valor", sa.Float, nullable=True),
        sa.Column("codigo_error", sa.SmallInteger, nullable=True),
        sa.Column("corregida", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "ix_lectura_estacion_variable_tiempo",
        "lectura",
        ["estacion_id", "variable_id", sa.text("tiempo DESC")],
    )
    op.create_table(
        "recepcion",
        sa.Column("recibido_en", sa.DateTime(timezone=True), primary_key=True),
        sa.Column("estacion_id", sa.Integer, primary_key=True),
        sa.Column("corregida", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("valida", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "mensaje_rechazado",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("estacion_codigo", sa.String(64), nullable=True),
        sa.Column("estacion_id", sa.Integer, nullable=True),
        sa.Column("recibido_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("motivo", sa.Text, nullable=False),
        sa.Column("fragmento", sa.Text, nullable=False),
        sa.Column("topico", sa.String(255), nullable=False),
    )
    op.create_index("ix_mensaje_rechazado_recibido", "mensaje_rechazado", ["recibido_en"])
    op.create_table(
        "alerta",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column("tipo", sa.String(64), nullable=False),
        sa.Column("estado", sa.String(16), nullable=False, server_default="Informative"),
        sa.Column("estacion_id", sa.Integer, nullable=True),
        sa.Column("abierta_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cerrada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("descripcion", sa.Text, nullable=False),
        sa.Column("evidencia", JSONType, nullable=True),
    )
    op.create_index(
        "ix_alerta_tipo_estacion_abierta", "alerta", ["tipo", "estacion_id", "cerrada_en"]
    )

    if op.get_bind().dialect.name == "postgresql":
        _timescaledb()


def _timescaledb() -> None:
    """Hypertables, compresión y agregados continuos (solo PostgreSQL)."""
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")

    # Sin conexión (--sql) no se puede preguntar la edición: se genera el esquema completo.
    complete = (
        op.get_context().as_sql
        or op.get_bind().scalar(sa.text("SHOW timescaledb.license")) != "apache"
    )

    # Lecturas: trozos de 7 días; los de más de 7 días se comprimen (ADR-0006).
    op.execute(
        "SELECT create_hypertable('lectura', 'tiempo', "
        "chunk_time_interval => INTERVAL '7 days', if_not_exists => TRUE, migrate_data => TRUE)"
    )
    # Una fila por mensaje recibido: mucho más pequeña que las lecturas.
    op.execute(
        "SELECT create_hypertable('recepcion', 'recibido_en', "
        "chunk_time_interval => INTERVAL '30 days', if_not_exists => TRUE, migrate_data => TRUE)"
    )

    if not complete:
        return

    op.execute(
        "ALTER TABLE lectura SET ("
        "timescaledb.compress, "
        "timescaledb.compress_segmentby = 'estacion_id, sensor_id, variable_id', "
        "timescaledb.compress_orderby = 'tiempo DESC')"
    )
    op.execute("SELECT add_compression_policy('lectura', INTERVAL '7 days', if_not_exists => TRUE)")

    # Los agregados continuos no se pueden crear dentro de una transacción.
    with op.get_context().autocommit_block():
        op.execute(
            """
            CREATE MATERIALIZED VIEW IF NOT EXISTS lectura_hora
            WITH (timescaledb.continuous) AS
            SELECT time_bucket(INTERVAL '1 hour', tiempo) AS hora,
                   estacion_id, sensor_id, variable_id,
                   sum(valor) AS suma, min(valor) AS minimo, max(valor) AS maximo,
                   count(valor) AS n
            FROM lectura
            GROUP BY hora, estacion_id, sensor_id, variable_id
            WITH NO DATA
            """
        )
        op.execute(
            "SELECT add_continuous_aggregate_policy('lectura_hora', "
            "start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour', "
            "schedule_interval => INTERVAL '1 hour', if_not_exists => TRUE)"
        )
        # Agregado diario construido sobre el horario (jerárquico). El promedio se
        # calcula como suma / número de lecturas, no como promedio de promedios.
        op.execute(
            """
            CREATE MATERIALIZED VIEW IF NOT EXISTS lectura_dia
            WITH (timescaledb.continuous) AS
            SELECT time_bucket(INTERVAL '1 day', hora) AS dia,
                   estacion_id, sensor_id, variable_id,
                   sum(suma) AS suma, min(minimo) AS minimo, max(maximo) AS maximo,
                   sum(n) AS n
            FROM lectura_hora
            GROUP BY dia, estacion_id, sensor_id, variable_id
            WITH NO DATA
            """
        )
        op.execute(
            "SELECT add_continuous_aggregate_policy('lectura_dia', "
            "start_offset => INTERVAL '7 days', end_offset => INTERVAL '1 day', "
            "schedule_interval => INTERVAL '1 day', if_not_exists => TRUE)"
        )


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        with op.get_context().autocommit_block():
            op.execute("DROP MATERIALIZED VIEW IF EXISTS lectura_dia")
            op.execute("DROP MATERIALIZED VIEW IF EXISTS lectura_hora")
    for table in (
        "alerta",
        "mensaje_rechazado",
        "recepcion",
        "lectura",
        "estacion_sensor",
        "estacion",
        "sensor_variable",
        "sensor_catalogo",
        "variable",
    ):
        op.drop_table(table)
