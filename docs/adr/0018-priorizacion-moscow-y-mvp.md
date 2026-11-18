# ADR-0018: Priorización MoSCoW y producto mínimo (MVP) acordado con el Product Owner

- Estado: Propuesta
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; decide el Director (Product Owner)
- Relacionado con: `RG-07`, `RG-03`, `R-03`, `ADR-0001`, `ADR-0021`; cronograma de replanificación

## Contexto

- El alcance completo (decenas de vistas, MQTT, analítica, despliegue) no cabe en el tiempo disponible con dos personas de dedicación parcial (`RG-07`).
- La entrega es el **2027-01-08**, con unas 153 horas netas del equipo en las semanas restantes (ver el cronograma).
- Hace falta una regla clara para decidir qué sale primero cuando la capacidad no alcanza.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. MoSCoW** (*Must, Should, Could, Won't*) | Simple de explicar y de negociar con el PO; fija un mínimo y el orden de recorte | Es cualitativa; no ordena dentro de cada categoría |
| **B. Costo del retraso / WSJF** | Ordena con un criterio económico | Requiere estimar valor y tamaño con datos que no existen todavía |
| **C. Modelo de Kano** | Útil para entender satisfacción del usuario | Requiere investigación de usuarios; excede el alcance |

## Decisión

Se usa **MoSCoW** sobre el Product Backlog, con un **MVP** definido como lo que está en *Must*: el conjunto mínimo para cumplir los objetivos específicos. Reglas:

1. Lo que está en *Must* se protege; lo demás entra según la velocidad real.
2. Si la capacidad no alcanza, **primero sale *Should*, luego *Could***; recortar *Must* exige decisión escrita del PO.
3. La clasificación se revisa en cada Review y en los puntos de decisión del cronograma.
4. El PO es quien decide; los estudiantes proponen y estiman el impacto.

La lista vigente de *Must*, *Should*, *Could* y *Won't* está en el cronograma de replanificación (sección 3) y, en su versión original, en el documento fundacional, sección 3.5.

## Justificación y fuentes

1. **MoSCoW** proviene de Clegg y Barker (1994) y es la técnica de priorización de DSDM, un método ágil con plazo fijo y alcance variable.
2. **Scrum Guide** (Schwaber y Sutherland, 2020): el PO es responsable de ordenar el Product Backlog; el alcance varía y la fecha del Sprint no.
3. **Alternativas descartadas** por falta de datos: el costo del retraso y WSJF se describen en Reinertsen (2009) y se usan en marcos de escala; requieren estimaciones de valor que el proyecto no tiene.

## Consecuencias

**Positivas:** el recorte se vuelve una decisión explícita y no un retraso oculto; el director sabe qué se entrega y qué queda para una fase posterior.

**Negativas / pendientes**
- Los requisitos quedan con una prioridad que hay que mantener actualizada en Azure Boards.
- Hay que medir la velocidad desde el Sprint 09 para sustituir la estimación por capacidad.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
