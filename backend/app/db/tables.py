"""Tablas de la base de datos para F2.2 (subconjunto de ``docs/arquitectura/datos/modelo_datos.md``).

Solo lo que necesita la ingesta: catálogo, estaciones y sus sensores, lecturas,
recepciones, mensajes rechazados y alertas. Cuentas, formatos del mensaje,
umbrales y archivos llegan con sus funcionalidades.

Se escribe con SQLAlchemy Core para poder probar la lógica con SQLite; en
producción es PostgreSQL con TimescaleDB (``ADR-0006``). La conversión de
``lectura`` y ``recepcion`` a *hypertables*, la compresión y los agregados
continuos están en la migración y **solo aplican en PostgreSQL**.
"""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

metadata = sa.MetaData()

JSONType = sa.JSON().with_variant(JSONB(), "postgresql")

ADMIN_STATES = ("New", "Active", "Deleted")
STATION_STATES = ("NoData", "Active", "Warning", "Error", "Inactive", "Hidden", "Deleted")
SENSOR_STATES = ("Ok", "Warning", "Offline")

variable = sa.Table(
    "variable",
    metadata,
    sa.Column(
        "id",
        sa.SmallInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    ),
    sa.Column("clave", sa.String(32), nullable=False, unique=True),  # identificador del contrato
    sa.Column("nombre", sa.String(64), nullable=False),
    sa.Column("simbolo", sa.String(16), nullable=False),
    sa.Column("unidad", sa.String(16), nullable=False),
    # Rangos físicos de la hoja técnica: sin definir mientras no se validen (PA-04, PA-32).
    sa.Column("minimo_fisico", sa.Float, nullable=True),
    sa.Column("maximo_fisico", sa.Float, nullable=True),
    # Valor centinela de falla del sensor para esta variable, si el sensor usa uno (PA-32).
    sa.Column("valor_centinela", sa.Float, nullable=True),
)

sensor_catalogo = sa.Table(
    "sensor_catalogo",
    metadata,
    sa.Column(
        "id",
        sa.SmallInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    ),
    sa.Column("clave", sa.String(32), nullable=False, unique=True),  # identificador del contrato
    sa.Column("nombre_corto", sa.String(64), nullable=False),
    sa.Column("fabricante", sa.String(128), nullable=True),
    sa.Column("modelo", sa.String(128), nullable=False),
    sa.Column("hoja_tecnica_url", sa.Text, nullable=True),
    sa.Column("activo", sa.Boolean, nullable=False, server_default=sa.true()),
)

sensor_variable = sa.Table(
    "sensor_variable",
    metadata,
    sa.Column("sensor_id", sa.SmallInteger, sa.ForeignKey("sensor_catalogo.id"), primary_key=True),
    sa.Column("variable_id", sa.SmallInteger, sa.ForeignKey("variable.id"), primary_key=True),
    # Rango físico de la variable *en ese sensor* (V-25); si es NULL se usa el de ``variable``.
    sa.Column("minimo_fisico", sa.Float, nullable=True),
    sa.Column("maximo_fisico", sa.Float, nullable=True),
)

estacion = sa.Table(
    "estacion",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("codigo", sa.String(32), nullable=False, unique=True),  # va en el tópico MQTT
    sa.Column("nombre", sa.String(128), nullable=False),
    sa.Column("descripcion", sa.Text, nullable=True),
    sa.Column("direccion", sa.Text, nullable=True),
    sa.Column("latitud", sa.Numeric(9, 6), nullable=True),
    sa.Column("longitud", sa.Numeric(9, 6), nullable=True),
    sa.Column("estado", sa.String(16), nullable=False, server_default="NoData"),
    sa.Column("nivel_alerta", sa.String(16), nullable=False, server_default="Ninguno"),
    sa.Column("primer_mensaje_en", sa.DateTime(timezone=True), nullable=True),
    sa.Column("ultimo_mensaje_en", sa.DateTime(timezone=True), nullable=True),  # hora de llegada
    sa.Column(
        "creada_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
    ),
    # Formato del mensaje MQTT asignado (V-27). NULL = formato base del contrato. Sin FK por compatibilidad con SQLite.
    sa.Column("formato_id", sa.Integer, nullable=True),
    sa.Column(
        "creada_por", sa.Uuid, nullable=True
    ),  # id del administrador; sin FK: el id se conserva al anonimizar
    sa.Column("eliminada_en", sa.DateTime(timezone=True), nullable=True),
    sa.Column("eliminada_por", sa.Uuid, nullable=True),
    sa.Column("motivo_eliminacion", sa.Text, nullable=True),
    sa.Column(
        "version", sa.Integer, nullable=False, server_default="1"
    ),  # control de versión optimista (RQ-37)
    sa.CheckConstraint(
        "estado IN ('" + "','".join(STATION_STATES) + "')", name="ck_estacion_estado"
    ),
)

estacion_sensor = sa.Table(
    "estacion_sensor",
    metadata,
    sa.Column("estacion_id", sa.Integer, sa.ForeignKey("estacion.id"), primary_key=True),
    sa.Column("sensor_id", sa.SmallInteger, sa.ForeignKey("sensor_catalogo.id"), primary_key=True),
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

# Hypertable en PostgreSQL con TimescaleDB (particionada por ``tiempo``).
lectura = sa.Table(
    "lectura",
    metadata,
    sa.Column("tiempo", sa.DateTime(timezone=True), primary_key=True),  # instante efectivo
    sa.Column("estacion_id", sa.Integer, primary_key=True),
    sa.Column("sensor_id", sa.SmallInteger, primary_key=True),
    sa.Column("variable_id", sa.SmallInteger, primary_key=True),
    sa.Column("valor", sa.Float, nullable=True),
    sa.Column("codigo_error", sa.SmallInteger, nullable=True),
    sa.Column("corregida", sa.Boolean, nullable=False, server_default=sa.false()),
)
sa.Index(
    "ix_lectura_estacion_variable_tiempo",
    lectura.c.estacion_id,
    lectura.c.variable_id,
    lectura.c.tiempo.desc(),
)

# Un mensaje por fila: base de los huecos y de la desconexión (RN-34), que se miden
# con la hora de llegada y no con la marca de tiempo de la estación.
recepcion = sa.Table(
    "recepcion",
    metadata,
    sa.Column("recibido_en", sa.DateTime(timezone=True), primary_key=True),
    sa.Column("estacion_id", sa.Integer, primary_key=True),
    sa.Column("corregida", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("valida", sa.Boolean, nullable=False, server_default=sa.true()),
)

mensaje_rechazado = sa.Table(
    "mensaje_rechazado",
    metadata,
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
    sa.Column("fragmento", sa.Text, nullable=False),  # truncado a 512 bytes
    sa.Column("topico", sa.String(255), nullable=False),
)
sa.Index("ix_mensaje_rechazado_recibido", mensaje_rechazado.c.recibido_en)

alerta = sa.Table(
    "alerta",
    metadata,
    sa.Column(
        "id",
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    ),
    sa.Column("tipo", sa.String(64), nullable=False),
    sa.Column("estado", sa.String(16), nullable=False, server_default="Informative"),
    sa.Column("estacion_id", sa.Integer, nullable=True),
    sa.Column("sensor_id", sa.SmallInteger, nullable=True),  # alertas por umbral (V-17)
    sa.Column("variable_id", sa.SmallInteger, nullable=True),
    sa.Column("abierta_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("cerrada_en", sa.DateTime(timezone=True), nullable=True),  # NULL = episodio abierto
    sa.Column("administrador_id", sa.Uuid, nullable=True),  # solo en las alertas por acción (RN-26)
    sa.Column("descripcion", sa.Text, nullable=False),
    sa.Column("evidencia", JSONType, nullable=True),
)
sa.Index(
    "ix_alerta_tipo_estacion_abierta", alerta.c.tipo, alerta.c.estacion_id, alerta.c.cerrada_en
)

administrador = sa.Table(
    "administrador",
    metadata,
    sa.Column("id", sa.Uuid, primary_key=True),
    sa.Column("nombre", sa.String(128), nullable=False),
    sa.Column(
        "correo", sa.String(254), nullable=False, unique=True
    ),  # normalizado: minúsculas, sin espacios (RQ-57)
    sa.Column(
        "hash_contrasena", sa.Text, nullable=True
    ),  # Argon2id (RNF-07); NULL en cuentas eliminadas (RN-20)
    sa.Column("hash_contrasena_anterior", sa.Text, nullable=True),  # RN-07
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

# Enlaces de cuenta: recuperación de contraseña (V-10) y activación (V-36), según ``tipo``. Solo se
# guarda el SHA-256 del token; vence, se usa una vez y uno nuevo invalida los anteriores (RF-92,
# RF-93, RF-353).
token_recuperacion = sa.Table(
    "token_recuperacion",
    metadata,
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
    sa.Column("tipo", sa.String(16), nullable=False, server_default="recuperacion"),
)
sa.Index(
    "ix_token_recuperacion_admin",
    token_recuperacion.c.administrador_id,
    token_recuperacion.c.creado_en,
)

# Generación de archivos de descarga (V-05). La tarea persiste en la base y el archivo vive en disco
# solo 12 horas (RN-40). Sin historial: de cada persona solo se conserva el último archivo.
descarga = sa.Table(
    "descarga",
    metadata,
    sa.Column("id", sa.Uuid, primary_key=True),
    sa.Column("ip_hash", sa.String(64), nullable=False),  # SHA-256 de la IP: no se guarda en claro
    sa.Column(
        "estado", sa.String(16), nullable=False
    ),  # Validating, Generating, Generated, Error, Canceled
    sa.Column("formato", sa.String(4), nullable=False),
    sa.Column("filtros", JSONType, nullable=False),
    sa.Column("filas_total", sa.Integer, nullable=True),
    sa.Column("filas_escritas", sa.Integer, nullable=False, server_default="0"),
    sa.Column("progreso", sa.SmallInteger, nullable=False, server_default="0"),
    sa.Column("cancelar_solicitada", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.Column("tamano_bytes", sa.BigInteger, nullable=True),
    sa.Column("ruta", sa.Text, nullable=True),  # NULL cuando el archivo ya no existe
    sa.Column("error", sa.Text, nullable=True),
    sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("vence_en", sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint(
        "estado IN ('Validating','Generating','Generated','Error','Canceled')",
        name="ck_descarga_estado",
    ),
)
sa.Index("ix_descarga_ip", descarga.c.ip_hash, descarga.c.creado_en)

# Solicitudes y descargas por IP, para el límite de uso (RN-40, PA-46).
descarga_acceso = sa.Table(
    "descarga_acceso",
    metadata,
    sa.Column(
        "id",
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    ),
    sa.Column("tipo", sa.String(10), nullable=False),  # generar o descargar
    sa.Column("ip_hash", sa.String(64), nullable=False),
    sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
)
sa.Index(
    "ix_descarga_acceso",
    descarga_acceso.c.tipo,
    descarga_acceso.c.ip_hash,
    descarga_acceso.c.ocurrido_en,
)

# Sesión en el servidor: se puede invalidar al cerrar sesión (RQ-07, RQ-48).
sesion = sa.Table(
    "sesion",
    metadata,
    sa.Column(
        "id", sa.String(64), primary_key=True
    ),  # SHA-256 del token; el token solo vive en la cookie
    sa.Column("administrador_id", sa.Uuid, sa.ForeignKey("administrador.id"), nullable=False),
    sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("vence_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("ultima_actividad_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("revocada_en", sa.DateTime(timezone=True), nullable=True),
)
sa.Index("ix_sesion_administrador", sesion.c.administrador_id)

# Intentos fallidos de inicio de sesión (RQ-05). La clave es un SHA-256: sin correos ni IP en claro.
intento_login = sa.Table(
    "intento_login",
    metadata,
    sa.Column(
        "id",
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    ),
    sa.Column("tipo", sa.String(8), nullable=False),  # cuenta o ip
    sa.Column("clave", sa.String(64), nullable=False),
    sa.Column("ocurrido_en", sa.DateTime(timezone=True), nullable=False),
    sa.CheckConstraint("tipo IN ('cuenta','ip')", name="ck_intento_login_tipo"),
)
sa.Index(
    "ix_intento_login_clave",
    intento_login.c.tipo,
    intento_login.c.clave,
    intento_login.c.ocurrido_en,
)

# Solo el usuario del bróker y las fechas: la contraseña la guarda el bróker y se
# muestra una sola vez (RN-28, RQ-61, RQ-93).
credencial_estacion = sa.Table(
    "credencial_estacion",
    metadata,
    sa.Column("estacion_id", sa.Integer, sa.ForeignKey("estacion.id"), primary_key=True),
    sa.Column("usuario_broker", sa.String(64), nullable=False, unique=True),
    sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("regenerada_en", sa.DateTime(timezone=True), nullable=True),
    sa.Column("revocada_en", sa.DateTime(timezone=True), nullable=True),
    sa.Column("sincronizada_con_broker", sa.Boolean, nullable=False, server_default=sa.false()),
)

formato_mensaje = sa.Table(
    "formato_mensaje",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("nombre", sa.String(64), nullable=False, unique=True),
    sa.Column("descripcion", sa.Text, nullable=True),
    sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("creado_por", sa.Uuid, nullable=True),
)

# Cada cambio crea una versión nueva; las anteriores no se editan (RF-264).
formato_version = sa.Table(
    "formato_version",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("formato_id", sa.Integer, sa.ForeignKey("formato_mensaje.id"), nullable=False),
    sa.Column("numero", sa.Integer, nullable=False),
    sa.Column("definicion", JSONType, nullable=False),
    sa.Column("vigente_desde", sa.DateTime(timezone=True), nullable=False),
    sa.Column("creado_por", sa.Uuid, nullable=True),
    sa.Column("activa", sa.Boolean, nullable=False, server_default=sa.false()),
    sa.UniqueConstraint("formato_id", "numero", name="uq_formato_version_numero"),
)
sa.Index(
    "ix_formato_version_formato_activa", formato_version.c.formato_id, formato_version.c.activa
)

# Marca de "vista" individual por administrador (RN-09). Solo existe la fila de las alertas vistas:
# la ausencia significa "sin ver" (RQ-73).
alerta_vista = sa.Table(
    "alerta_vista",
    metadata,
    sa.Column(
        "alerta_id",
        sa.BigInteger().with_variant(sa.Integer, "sqlite"),
        sa.ForeignKey("alerta.id"),
        primary_key=True,
    ),
    sa.Column("administrador_id", sa.Uuid, primary_key=True),
    sa.Column("vista_en", sa.DateTime(timezone=True), nullable=False),
)

# Umbrales por variable; una fila con ``estacion_id`` NULL es el global y una con estación lo
# sobrescribe (propuesta por defecto de PA-24).
umbral = sa.Table(
    "umbral",
    metadata,
    sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
    sa.Column("variable_id", sa.SmallInteger, sa.ForeignKey("variable.id"), nullable=False),
    sa.Column("estacion_id", sa.Integer, sa.ForeignKey("estacion.id"), nullable=True),
    sa.Column("advertencia", sa.Float, nullable=False),
    sa.Column("critico", sa.Float, nullable=False),
    sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("actualizado_por", sa.Uuid, nullable=True),
    sa.CheckConstraint("advertencia < critico", name="ck_umbral_orden"),  # RF-144
)
sa.Index("ix_umbral_variable_estacion", umbral.c.variable_id, umbral.c.estacion_id)

# Parámetros del sistema (V-15): intervalo de actualización y tiempo máximo sin mensajes.
configuracion = sa.Table(
    "configuracion",
    metadata,
    sa.Column("clave", sa.String(64), primary_key=True),
    sa.Column("valor", sa.String(256), nullable=False),
    sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False),
    sa.Column("actualizado_por", sa.Uuid, nullable=True),
    sa.Column("version", sa.Integer, nullable=False, server_default="1"),
)
