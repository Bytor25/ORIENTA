# Registro de decisiones (ADR)

Cada decisión de proceso o de arquitectura tiene un archivo `NNNN-titulo-corto.md` con contexto, opciones, decisión, **justificación con fuentes**, consecuencias y aceptación. El formato está en [plantilla.md](plantilla.md). Un ADR aceptado no se edita: se reemplaza con otro.

Las referencias completas están en el documento fundacional ([../gestion/documento_fundacional_metodologia.md](../gestion/documento_fundacional_metodologia.md), sección 12).

## ADR de proceso

| ID | Decisión | Estado | Archivo |
|----|----------|--------|---------|
| `ADR-0001` | Scrum adaptado con plantilla Agile, Sprints de 1 semana y Releases cada 2 | Aceptada | [0001](0001-metodologia-scrum-adaptado.md) |
| `ADR-0002` | Azure Boards para el trabajo y Azure Repos (privado) para el código | Aceptada | [0002](0002-azure-boards-y-azure-repos.md) |
| `ADR-0003` | GitFlow simplificado | Propuesta | [0003](0003-gitflow-simplificado.md) |
| `ADR-0014` | Monorepo | Propuesta | [0014](0014-monorepo.md) |
| `ADR-0018` | Priorización MoSCoW y MVP acordado con el PO | Propuesta | [0018](0018-priorizacion-moscow-y-mvp.md) |
| `ADR-0019` | Documentación como código y registro de decisiones | Propuesta | [0019](0019-documentacion-como-codigo-y-registro-de-decisiones.md) |
| `ADR-0020` | Definition of Ready y Definition of Done | Propuesta | [0020](0020-definition-of-ready-y-definition-of-done.md) |
| `ADR-0021` | Control de cambios del alcance, los requisitos y los documentos | Propuesta | [0021](0021-control-de-cambios-de-alcance-y-documentos.md) |

## ADR técnicos (HU-1.2.3)

Sustentados en [`analisis_comparativo_stack.md`](../arquitectura/analisis_comparativo_stack.md) y [`arquitectura.md`](../arquitectura/arquitectura.md). Todos están en estado *Propuesta* hasta que el PO los acepte y quede en el acta del Release. Cada uno indica el spike que falta para validarlo.

| ID | Decisión | Estado | Validación pendiente | Archivo |
|----|----------|--------|----------------------|---------|
| `ADR-0004` | Backend en Python 3.12 con FastAPI | Propuesta | — | [0004](0004-backend-python-fastapi.md) |
| `ADR-0005` | Frontend en Next.js (reutiliza el prototipo); reemplaza la propuesta React + Vite | Propuesta | Memoria del contenedor | [0005](0005-frontend-nextjs-reutilizacion.md) |
| `ADR-0006` | PostgreSQL con TimescaleDB autoalojado; lecturas en formato largo | Propuesta | `SPK-03` | [0006](0006-postgresql-timescaledb.md) |
| `ADR-0007` | Bróker MQTT propio (Mosquitto 2); cambia `R-10` | Propuesta | `SPK-02` | [0007](0007-broker-mqtt-mosquitto-propio.md) |
| `ADR-0008` | Visualización con Recharts; **reemplazada por Apache ECharts** (ver actualización 2026-12-27) | Propuesta | `SPK-04` | [0008](0008-visualizacion-recharts.md) |
| `ADR-0009` | Oracle *Always Free* con VPS de respaldo | Propuesta | `SPK-01` | [0009](0009-despliegue-oracle-always-free.md) |
| `ADR-0010` | Cola de tareas sobre PostgreSQL | Propuesta | `SPK-05` | [0010](0010-tareas-en-segundo-plano.md) |
| `ADR-0012` | Mapas con Leaflet y OpenStreetMap; geocodificación con Nominatim | Propuesta | Elegir proveedor de teselas para producción (`PA-45`) | [0012](0012-mapas-y-geocodificacion.md) |
| `ADR-0013` | Autenticación con sesiones en el servidor y contraseñas Argon2id | Propuesta | `PA-29`, `PA-40`, `PA-48` | [0013](0013-autenticacion-y-sesiones.md) |
| `ADR-0015` | Análisis estático y calidad en el pipeline (Ruff, ESLint, Prettier, detector de secretos) | Propuesta | Ejecutar el pipeline en Azure; decidir SonarQube | [0015](0015-analisis-estatico-y-calidad-en-el-pipeline.md) |
| `ADR-0017` | Proveedor de correo: Gmail en desarrollo, SMTP estándar | Propuesta | `PC-07`, `D-12` | [0017](0017-proveedor-de-correo.md) |
| `ADR-0016` | Monolito modular con procesos separados | Propuesta | — | [0016](0016-monolito-modular.md) |
| `ADR-0022` | Descargas en un hilo del servidor mientras llega el *worker* (desvío temporal de `ADR-0010`) | Propuesta | `SPK-05` | [0022](0022-descargas-con-hilo-del-servidor-mientras-llega-el-worker.md) |
| `ADR-0023` | Base de datos en Tiger Cloud y secretos en Infisical; cambia el alojamiento de `ADR-0006` | Propuesta | `PC`: quién paga Tiger | [0023](0023-tiger-cloud-e-infisical.md) |

## ADR pendientes de pasar a archivo

`ADR-0011` (librerías de aprendizaje automático y exportación de modelos, `SPK-06`): hoy está solo en la tabla del documento fundacional original (`docs/proyecto/context/documento_fundacional.md` §4.4). Se crea al decidirse.
