"""Catálogo inicial de sensores y variables (especificación §2.3).

Las unidades están validadas con las hojas técnicas (``PA-04``). **Los rangos
físicos y los valores centinela quedan sin definir (NULL)**: no están validados
ni en la especificación ni en el repositorio. Mientras sean NULL, la ingesta no
descarta valores fuera de rango ni trata ninguno como centinela. Cárguelos cuando
se cierren ``PA-32`` y ``PC-09``.
"""

from __future__ import annotations

import sqlalchemy as sa

from app.db import tables as t

# clave, nombre, símbolo, unidad
VARIABLES: tuple[tuple[str, str, str, str], ...] = (
    ("temperature", "Temperatura", "T", "°C"),
    ("humidity", "Humedad", "HR", "% HR"),
    ("co2", "CO₂", "CO₂", "ppm"),
    ("co", "CO", "CO", "ppm"),
    ("o3", "O₃", "O₃", "ppm"),
    ("ch2o", "CH₂O (formaldehído)", "CH₂O", "mg/m³"),
    ("no2", "NO₂", "NO₂", "ppm"),
    ("tvoc", "TVOC", "TVOC", "mg/m³"),
    ("pm10", "PM10", "PM10", "µg/m³"),
    ("pm25", "PM2.5", "PM2.5", "µg/m³"),
    ("pm1", "PM1", "PM1", "µg/m³"),
)

# clave, nombre corto, modelo, variables
SENSORS: tuple[tuple[str, str, str, tuple[str, ...]], ...] = (
    (
        "winsen",
        "Winsen",
        "Winsen ZPHS01B (módulo multisensor)",
        (
            "temperature",
            "humidity",
            "co2",
            "co",
            "o3",
            "ch2o",
            "no2",
            "tvoc",
            "pm10",
            "pm25",
            "pm1",
        ),
    ),
    ("honeywell", "Honeywell", "Honeywell HPM Series HPMA115S0-XXX", ("pm10", "pm25", "pm1")),
    ("am2305b", "AM2305B", "AM2305B", ("temperature", "humidity")),
)


def seed_catalog(connection: sa.Connection) -> None:
    """Inserta variables, sensores y la matriz de variables por sensor (idempotente)."""
    existing = {row.clave for row in connection.execute(sa.select(t.variable.c.clave))}
    for clave, nombre, simbolo, unidad in VARIABLES:
        if clave not in existing:
            connection.execute(
                sa.insert(t.variable).values(
                    clave=clave, nombre=nombre, simbolo=simbolo, unidad=unidad
                )
            )
    variable_ids = {
        row.clave: row.id
        for row in connection.execute(sa.select(t.variable.c.id, t.variable.c.clave))
    }
    existing_sensors = {
        row.clave for row in connection.execute(sa.select(t.sensor_catalogo.c.clave))
    }
    for clave, corto, modelo, variables in SENSORS:
        if clave in existing_sensors:
            continue
        sensor_id = connection.execute(
            sa.insert(t.sensor_catalogo).values(clave=clave, nombre_corto=corto, modelo=modelo)
        ).inserted_primary_key[0]
        for v in variables:
            connection.execute(
                sa.insert(t.sensor_variable).values(
                    sensor_id=sensor_id, variable_id=variable_ids[v]
                )
            )
