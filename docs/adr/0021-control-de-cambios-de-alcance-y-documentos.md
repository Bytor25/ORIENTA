# ADR-0021: Control de cambios del alcance, los requisitos y los documentos

- Estado: Propuesta (en uso: `gestion_cambios.md` ya registra `GC-001` a `GC-006` y siguientes)
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; decide el Director (Product Owner)
- Relacionado con: `RG-03`, `RG-07`, `ADR-0018`, `ADR-0019`

## Contexto

- Los requisitos cambian por reuniones con los investigadores; cada cambio afecta a varios documentos (especificación, contexto, riesgos, costos, cronograma).
- Sin control, el alcance crece sin que se mueva la fecha (`RG-03`, `RG-07`).
- La sustentación necesita demostrar **qué cambió, quién lo decidió y por qué**.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Registro formal `GC-xxx` + Issues en Azure Boards + decisión del PO** | Trazable; el PO decide con el impacto a la vista | Algo de burocracia por cambio |
| **B. Cambios informales en reunión y correo** | Sin esfuerzo | No deja evidencia; los documentos se contradicen |
| **C. Comité de control de cambios** | Riguroso | Desproporcionado para dos estudiantes y un director |

## Decisión

Hay **tres registros**, cada uno para un tipo de cambio:

| Qué cambia | Dónde se registra | Formato |
|------------|-------------------|---------|
| Requisitos, alcance y contexto | `gestion_cambios.md` | `GC-xxx` con origen, decisiones (`D-xx`), interpretaciones (`I-xx`) y cambios por documento |
| Decisiones técnicas o de proceso | `/docs/adr/` | ADR nuevo; el anterior se marca *Reemplazada por* |
| Software | `CHANGELOG.md` y tags de Azure Repos | *Keep a Changelog* + SemVer, por Release |

**Flujo para cambios de alcance**
1. Se registra como Issue en Azure Boards (origen: reunión, correo o hallazgo).
2. El equipo estima su impacto en Story Points y en fechas y propone qué sale para compensarlo (`ADR-0018`).
3. El PO decide en la siguiente Review, o de forma asíncrona si es urgente.
4. Si se aprueba, se registra un `GC-xxx`, se actualizan los documentos afectados y el backlog, y se anota en la columna *Cambio* de la matriz de riesgos si crea o modifica riesgos.

## Justificación y fuentes

1. **Gestión de cambios en requisitos:** ISO/IEC/IEEE 29148:2018 exige trazabilidad bidireccional y gestión de cambios de requisitos.
2. **El PO decide el alcance:** Scrum Guide (Schwaber y Sutherland, 2020); el backlog es dinámico y el PO es responsable de su contenido.
3. **Versionado del software:** *Semantic Versioning* (Preston-Werner) y *Keep a Changelog*.
4. **Documentación suficiente:** Ambler (2002), ver `ADR-0019`: se registra lo necesario para justificar cada cambio y no más.

## Consecuencias

**Positivas:** historial auditable de decisiones; el director ve el costo de cada cambio.

**Negativas / pendientes**
- Registrar la replanificación del cronograma (entrega 2027-01-08) como `GC-xxx` nuevo.
- Mantener sincronizados los documentos que cada `GC` dice haber modificado.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
