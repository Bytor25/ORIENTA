# ADR-0023: Base de datos en Tiger Cloud y secretos en Infisical

- Estado: Propuesta
- Fecha: 2026-12-14
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0006` (cambia el alojamiento), `R-01`, `R-11`, `RG-05`, `B-01`

## Contexto

El equipo decidió usar Tiger Cloud para la base de datos e Infisical para los secretos; las cuentas ya
están creadas. Se pide además poder cambiar de base de datos cambiando solo sus datos de conexión.

## Opciones consideradas

- **A. Seguir autoalojado (`ADR-0006`):** costo cero, pero hay que operar y respaldar el servidor.
- **B. Tiger Cloud:** administrado y con TimescaleDB completo; se paga (desde US$30 al mes).

## Decisión

Opción B **para las pruebas**; para producción se prevé Aiven for PostgreSQL. La conexión queda definida por `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` y
`DB_SSLMODE`, leídos de Infisical. El modelo de lecturas de `ADR-0006` no cambia.

## Justificación y fuentes

Respaldos y recuperación sin administrar el servidor. Comparación, precios y fuentes en
[`tiger_cloud_e_infisical.md`](../arquitectura/tiger_cloud_e_infisical.md).

## Consecuencias

- Volver a la base autoalojada es cambiar los secretos y restaurar una copia de los datos.
- **Pendiente:** el costo no cabe en el supuesto de capa gratuita (`R-01`, `R-11`). Hay que decidir
  quién paga antes de que termine la prueba de 30 días.
- **Pendiente:** confirmar la edición de TimescaleDB de Aiven. Con la Apache no hay compresión ni
  agregados continuos, que son parte de la justificación de `ADR-0006`.
- **Pendiente:** un usuario con menos privilegios para la API.
- La aplicación depende de Infisical para arrancar cuando está configurado.

## Aceptación

Pendiente de registrar en el acta del Release.
