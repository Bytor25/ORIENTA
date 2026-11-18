# ADR-0019: Documentación como código y registro de decisiones (ADR)

- Estado: Propuesta
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0002`, `ADR-0014`, `PC-11`, `OE1`

## Contexto

- El objetivo específico 1 exige definir las etapas del ciclo de vida y los **artefactos de cada una**; el trabajo se sustenta ante un comité.
- Solo se esperan los entregables técnicos que define Scrum; no se pide un formato especial (`PC-11`).
- La documentación debe poder heredarla quien opere la plataforma (`RG-04`).
- Sin registro, las decisiones técnicas y de proceso se olvidan o se contradicen (por ejemplo, hay identificadores de riesgo repetidos entre documentos).

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Markdown en el repositorio + ADR** | Se versiona y se revisa con el código; no depende de una herramienta; diff legible | Menos cómodo para quien no use Git |
| **B. Wiki como fuente principal** | Cómoda de editar | No se versiona con el código; se desactualiza |
| **C. Documentos de Word o PDF** | Familiar para el comité | No se versionan bien; difícil de revisar por PR |

## Decisión

1. La documentación técnica vive en **Markdown dentro de `/docs`** y se revisa en los mismos PR que el código.
2. La Wiki de Azure DevOps se usa para lo que no depende de una versión del código: **actas**, acuerdos de trabajo e índices.
3. Las decisiones técnicas y de proceso se registran como **ADR** en `/docs/adr/NNNN-titulo.md` con el formato de Nygard (contexto, opciones, decisión, consecuencias), más una sección de **justificación y fuentes** y una de **aceptación**.
4. Un ADR **no se edita** una vez aceptado: se reemplaza con otro y el anterior queda como *Reemplazada por*.
5. Los documentos se escriben **si alguien los necesita** (director, comité, operador o equipo), con un dueño por documento.

## Justificación y fuentes

1. **ADR:** Nygard (2011) propone registrar decisiones arquitectónicas en documentos cortos, numerados e inmutables.
2. **Documentación suficiente:** Ambler (2002) y Rüping (2003) sostienen que la documentación ágil debe existir por una necesidad concreta, ser suficiente y mantenerse junto al trabajo.
3. **Documentación como código:** Gentle (2017) describe tratar la documentación con las mismas herramientas y flujos que el código.
4. **Trazabilidad de requisitos:** ISO/IEC/IEEE 29148:2018.

## Consecuencias

**Positivas:** cada decisión se puede consultar con su justificación citada (sirve para la sustentación); los cambios quedan en el historial.

**Negativas / pendientes**
- Hay que **crear `docs/adr/`** y mover los ADR hoy descritos solo en el documento fundacional (`ADR-004` a `ADR-017`) a archivos propios. En este momento solo existen los de proceso.
- Hay que sincronizar los identificadores: unos documentos usan `ADR-001` y estos archivos usan `ADR-0001`.
- Existe una duplicidad de identificadores de riesgo (`RG-15` a `RG-17`) que debe resolverse en la siguiente revisión.

## Aceptación

Pendiente de registrar en el acta del Release (ver documento fundacional, sección 9).
