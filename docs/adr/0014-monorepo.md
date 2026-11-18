# ADR-0014: Monorepo

- Estado: Propuesta (en uso: `backend/`, `frontend/` y `scripts/` están en el mismo repositorio)
- Fecha: 2026-10-01
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0002`, `ADR-0003`, `RG-04`

## Contexto

- Dos personas mantienen el backend, el frontend, el simulador, los notebooks de calibración, el contrato MQTT y la documentación.
- Un cambio de contrato (por ejemplo, un campo del mensaje MQTT o de la API) afecta a varias partes a la vez.
- Quien herede la plataforma debe encontrar todo en un solo lugar (`RG-04`).

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Monorepo** | Un solo PR cambia contrato, backend y frontend; un único historial y *pipeline*; fácil de heredar | Un *pipeline* más grande; no hay permisos por componente (irrelevante con dos personas) |
| **B. Un repositorio por componente** | Despliegues independientes | Coordinar versiones entre repositorios; más trabajo de gestión para dos personas |

## Decisión

Se usa **un monorepo** privado en Azure Repos con esta estructura de primer nivel: `backend/`, `frontend/`, `scripts/`, `docs/` (incluye `docs/adr/`), y, cuando se creen, `contracts/mqtt/`, `analytics/notebooks/` y `simulator/`.

## Justificación y fuentes

1. **Cambios atómicos entre componentes:** el trabajo de integración continua se simplifica cuando todo versiona junto (Humble y Farley, 2010).
2. **Documentación como código:** la documentación se revisa en el mismo PR que el código que describe (`ADR-0019`).
3. **Escala del proyecto:** dos desarrolladores, un servidor y un presupuesto fijo no justifican la complejidad de varios repositorios (mismo razonamiento que la elección de monolito modular del documento fundacional, sección 8.5).

## Consecuencias

**Positivas:** trazabilidad simple; un solo `README` de arranque; despliegue reproducible.

**Negativas / pendientes**
- Los *pipelines* deben ejecutar solo lo que cambió, para no alargar las pruebas.
- Si el proyecto creciera con más equipos, habría que reevaluarlo.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
