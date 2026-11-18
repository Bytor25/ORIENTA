# ADR-0001: Scrum adaptado con plantilla Agile, Sprints de 1 semana y Releases cada 2 Sprints

- Estado: Aceptada (registrada en el documento fundacional v1; falta el acta del Release que recoja la aceptación formal)
- Fecha: 2026-10-01
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `R-03`, `R-04`, `RG-03`, `RG-07`, `RG-19`, `PC-11`, `OE1`

## Contexto

- El equipo son **dos estudiantes con dedicación parcial** (`R-04`), de unas 15 horas semanales cada uno (por confirmar).
- Los requisitos **siguen abiertos**: hay muchos puntos abiertos (`PA-xx`, `PC-xx`) y la especificación cambió varias veces (`GC-001` a `GC-006` y siguientes).
- Las estaciones reales no estarán listas desde el inicio (`RG-01`, `S-03`); hay que trabajar con un simulador.
- El producto trata **datos indicativos** de sensores de bajo costo (`R-07`): la criticidad es baja.
- El trabajo es un **trabajo de grado**: toda decisión debe poderse justificar teóricamente y citar en la sustentación.
- El objetivo específico 1 pide definir las etapas del ciclo de vida y los artefactos de cada una.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Ciclo en cascada o en V** (plan completo antes de construir) | Artefactos y etapas muy claros; fácil de explicar | Los requisitos no están cerrados; un cambio tardío es muy caro; el producto real solo se ve al final |
| **B. Scrum adaptado** (iterativo e incremental, Sprints cortos) | Absorbe el cambio; entrega incrementos verificables; el PO prioriza cada semana; eventos y artefactos mínimos | Exige disciplina de un equipo de dos; algunos roles se acumulan en una persona |
| **C. Kanban puro** | Flujo continuo; límite de trabajo en curso | Sin ritmo de revisión con el PO; menos adecuado para demostrar etapas ante el comité |
| **D. Marco pesado (CMMI para desarrollo)** | Procesos medibles y repetibles | Sobrecarga de proceso para dos personas y una aplicación de criticidad baja |

## Decisión

Se adopta la **opción B: Scrum adaptado**, ejecutado con la **plantilla Agile** de Azure DevOps (proceso heredado `Agile-IDI-FR-05`):

| Parámetro | Valor |
|-----------|-------|
| Sprint | 1 semana (lunes a domingo; se trabaja de lunes a viernes) |
| Release | Cada 2 Sprints, con tag de versión y acta |
| Eventos | Planning (lunes, ≤ 1,5 h), Daily (15 min, puede ser asíncrono), Refinamiento (miércoles, 45 min), Review (viernes, 30 a 45 min) y Retrospectiva (viernes, 30 min) |
| Límite de trabajo en curso | 2 en *En desarrollo* y 2 en *En revisión de código* |
| Roles | Product Owner: el Director. Scrum Master y Developer: Estudiante 1. Developer: Estudiante 2 |

La plantilla Agile se elige porque permite registrar **horas estimadas y reales** en las tareas (*Original Estimate*, *Completed Work*), usar **User Stories con Story Points** y distinguir *Resolved* (implementado) de *Hecho* (aceptado por el PO). "Agile" en Azure DevOps es una plantilla, no una metodología: con ella se ejecuta Scrum.

## Justificación y fuentes

1. **Factores de Boehm y Turner (2003).** Para elegir entre agilidad y disciplina se evalúan tamaño, criticidad, dinamismo, personal y cultura. El proyecto tiene **tamaño pequeño** (2 personas), **criticidad baja** (datos indicativos) y **dinamismo alto** (requisitos abiertos); esos tres factores favorecen un enfoque ágil. Personal y cultura se evalúan de forma cualitativa en el documento fundacional (sección 7.2).
2. **Scrum Guide** (Schwaber y Sutherland, 2020): Scrum es un marco ligero, con Sprints de un mes o menos y eventos más cortos en Sprints más cortos; permite equipos pequeños y deja al PO ordenar el backlog.
3. **Scrum en equipos pequeños:** Rising y Janoff (2000) describen su uso en equipos pequeños; Boehm (2002) recomienda adoptar los métodos ágiles con cuidado y según el contexto.
4. **Evidencia empírica:** Dybå y Dingsøyr (2008) y Dingsøyr et al. (2012) revisan estudios sobre desarrollo ágil; Serrador y Pinto (2015) asocian las prácticas ágiles con mejores resultados percibidos de proyecto. Son evidencia a favor, no una garantía para este caso.
5. **Kanban dentro del Sprint:** el límite de trabajo en curso proviene de Anderson (2010) y Kniberg y Skarin (2010).
6. **CMMI descartado** (CMMI Product Team, 2010; Boehm y Turner, 2003): la carga de proceso no se justifica para dos personas y una aplicación de criticidad baja.

## Consecuencias

**Positivas**
- Los requisitos pueden cambiar entre Sprints sin rehacer un plan completo.
- Cada Review produce evidencia (incremento, acta) para la sustentación.
- La trazabilidad objetivo → épica → feature → historia → prueba queda en Azure Boards.

**Negativas y desviaciones frente a Scrum puro** (se documentan en el documento fundacional, sección 7.4)
- El Scrum Master es también Developer.
- El PO es también evaluador académico (`RG-19`): cada Review separa la aceptación de las historias de las observaciones académicas.
- El "Release cada 2 Sprints" no es un evento de Scrum: es una adaptación del proyecto.
- Los eventos consumen unas 3 de las 15 horas semanales de cada estudiante (20 %).
- El cronograma se replanificó el 2026-11-18 (entrega el 2027-01-08); la metodología no cambia.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
