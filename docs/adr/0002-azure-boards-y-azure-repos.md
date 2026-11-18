# ADR-0002: Azure Boards para el trabajo y Azure Repos (repositorio privado) para el código

- Estado: Aceptada (registrada en el documento fundacional v1; falta el acta del Release)
- Fecha: 2026-10-01
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0001`, `ADR-0003`, `ADR-0014`, `RG-04`, `PC-06`, `PC-07`

## Contexto

- Hace falta un solo lugar para el backlog, las iteraciones, las horas, el código y la trazabilidad con la matriz objetivo → historia → commit → prueba.
- El código no debe ser público mientras no se defina la licencia (`S-10`, `PC-14`).
- Quien opere la plataforma después del trabajo de grado debe poder heredar el proyecto (`RG-04`).
- La organización de Azure DevOps ya está creada; el código vive en Azure Repos.

## Opciones consideradas

> **Nota de reconstrucción.** El repositorio documenta la elección de Azure DevOps y los motivos de la plantilla, pero **no las alternativas que se evaluaron**. La tabla siguiente reconstruye el análisis para completar el ADR; el equipo debe confirmarla o corregirla.

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Azure DevOps** (Boards, Repos, Pipelines, Wiki) | Un solo sistema; plantilla Agile con horas y Story Points; work items enlazados con commits y PR; políticas de rama; Wiki para actas | Curva de configuración; la transferencia de la organización debe planearse |
| **B. GitHub con Projects** | Muy difundido; repositorio privado gratuito | Menos soporte nativo de horas estimadas y reales; el seguimiento de iteraciones y Delivery Plans es más limitado |
| **C. Jira + repositorio aparte** | Muy completo para Scrum | Dos herramientas; costo o límites del plan gratuito |

## Decisión

Se usa **Azure DevOps**: **Azure Boards** para el trabajo y **Azure Repos** (repositorio **privado**) para el código; la Wiki guarda actas y acuerdos. Toda la configuración se hace desde la interfaz gráfica.

## Justificación y fuentes

1. **Trazabilidad:** enlazar work items con commits y PR permite demostrar la cadena requisito → código → prueba (documentación de Azure DevOps en Microsoft Learn; ISO/IEC/IEEE 29148:2018 para la trazabilidad de requisitos).
2. **Esfuerzo medible:** la plantilla Agile registra *Original Estimate* y *Completed Work*, que son la evidencia de esfuerzo del informe final (ver `ADR-0001`).
3. **Políticas de rama y revisión:** las políticas de rama de Azure Repos hacen cumplir la revisión de código del `ADR-0003` (Humble y Farley, 2010, sobre integración continua y control de calidad en el flujo de entrega).

## Consecuencias

**Positivas:** una sola fuente de verdad; consultas y dashboards para el seguimiento; los documentos de gestión y el código se revisan por PR.

**Negativas / pendientes**
- La organización debe transferirse al Investigador 1 o a una cuenta institucional al terminar (`RG-04`, `PC-06`, `PC-07`).
- Depende de las condiciones vigentes del plan gratuito de Azure DevOps (verificar).

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
