# ADR-0020: Definition of Ready y Definition of Done

- Estado: Propuesta
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0001`, `ADR-0003`, `ADR-0018`, `ADR-0021`, `RG-19`

## Contexto

- Con dos developers y Sprints de una semana, una historia mal definida o "casi terminada" consume un Sprint completo.
- El PO acepta el producto y es a la vez evaluador académico (`RG-19`): se necesita un criterio objetivo de "terminado".
- Los casos de prueba y la matriz de trazabilidad dependen de que cada historia tenga criterios de aceptación y requisitos asociados.

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. DoR y DoD explícitas, revisadas por el PO** | Menos retrabajo; criterio común de calidad | Trabajo inicial para acordarlas |
| **B. Solo DoD** (como pide el Scrum Guide) | Mínimo exigido por Scrum | No evita que entren historias sin criterios de aceptación |
| **C. Sin criterios escritos** | Sin esfuerzo | Calidad dependiente de la persona; difícil de sustentar |

## Decisión

Se adoptan una **Definition of Ready (DoR)** y una **Definition of Done (DoD)** escritas, que el PO avala y que se revisan en la Retrospectiva.

**DoR** (historia lista para entrar a un Sprint): forma "Como `<rol>`, quiero… para…"; criterios de aceptación *Dado / Cuando / Entonces*; requisitos asociados (`RF`, `RN`, `RNF`); estimación en Story Points de 8 o menos; sin `PA` o `PC` que la bloquee (o con propuesta por defecto avalada); mockup de la vista si tiene interfaz.

**DoD** (historia terminada): pasa linter, formateador y verificación de tipos; tiene pruebas automatizadas y todas pasan; PR revisado por el otro developer y fusionado en `develop`; migración de base de datos y esquema de la API actualizados si cambian; sin secretos en el repositorio; documentación afectada actualizada; desplegada en `pruebas` con los criterios verificados; **aceptada por el PO** (*Validación PO* → *Hecho*).

La lista detallada vive en el documento fundacional, sección 3.4, y en la Wiki `Acuerdos de trabajo`.

## Justificación y fuentes

1. **DoD:** el Scrum Guide (Schwaber y Sutherland, 2020) la define como el compromiso de calidad del Incremento.
2. **DoR:** no es parte del Scrum Guide; es una práctica de refinamiento que se apoya en el criterio INVEST (Wake, 2003) y en las historias de usuario con criterios de aceptación (Cohn, 2004).
3. **"Hecho" significa desplegado y verificado:** Humble y Farley (2010) sostienen que un cambio no está terminado mientras no se ha integrado y desplegado en un entorno similar al de uso.
4. **Estimación de tamaño máximo:** una historia de más de 8 puntos no cabe en un Sprint de una semana con dos personas.

## Consecuencias

**Positivas:** criterio objetivo de aceptación; menos historias que se arrastran de un Sprint a otro; evidencia de calidad para la sustentación.

**Negativas / pendientes**
- La DoD exige pruebas y despliegue en `pruebas` por historia, lo que reduce la velocidad inicial. Con la capacidad actual (cronograma de replanificación) el equipo debe vigilar que no consuma la reserva.
- Hay que confirmar con el PO que la lista actual es la que quiere.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
