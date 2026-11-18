# Acta del Release NN: borrador para la Review del 2026-11-20

**Proyecto:** Plataforma web de monitoreo de calidad del aire (IDI-FR-05).
**Estado:** **BORRADOR.** Nada de lo que está aquí está aceptado todavía. Se llena en la Review y se copia a la Wiki (`Actas/Release-NN`).
**Release:** NN. *Número por confirmar: no hay tags en el repositorio. Si este es el primer cierre formal, se propone el tag `v0.1.0` (HU-1.4.1).*
**Sprints incluidos:** hasta el Sprint 08 (16 a 22 de noviembre).
**Fecha de la Review:** viernes 2026-11-20 (`HT-03r`).
**Asistentes:** Director (Product Owner), Estudiante 1 y Estudiante 2 *(por confirmar)*.
**Cómo se usa:** el director marca una decisión por fila. Las dos decisiones del director van **separadas** (sección 3 como PO y sección 4 como evaluador académico, `RG-19`).

---

## 1. Qué se presenta

### 1.1 Funcionalidades (Features) para validar

| Feature | Escenario de validación | Evidencia | Estado propuesto |
|---------|-------------------------|-----------|------------------|
| **F1.1** Planeación y metodología | 1. El PO revisa el documento fundacional y confirma que el alcance, las restricciones y la metodología coinciden con lo acordado. 2. El PO revisa el plan de riesgos y confirma que cubre `RG-01` a `RG-17`. 3. El PO revisa el plan de costos y confirma que la proyección a 24 meses cabe en $2.000.000 COP e incluye la variación por estaciones, sensores y variables | Documentos de la sección 2.1. *El plan de riesgos detalla los críticos y altos y remite a la contextualización y al fundacional para el resto de `RG-xx`; el PO debe confirmar que eso basta para el escenario 2* | Por validar |
| **F1.2** Requisitos y diseño | 1. El PO revisa la especificación y confirma que refleja lo acordado. 2. El PO navega los mockups y los aprueba. 3. El PO revisa la arquitectura y el modelo de datos y confirma que el stack cabe en el presupuesto y en Oracle *Always Free* | Secciones 2.2 y 2.3; **los mockups los presenta Estudiante 2 (pendiente)** | Por validar. El escenario 2 depende de los mockups |

### 1.2 Historias presentadas

| Historia | Entregable | Estado |
|----------|------------|--------|
| HU-1.1.1 Documento fundacional y decisión de metodología | `docs/gestion/documento_fundacional_metodologia.md` y 8 ADR de proceso | Terminada, sin aceptación |
| HU-1.1.2 Plan de gestión de riesgos | `documentos/context/plan_gestion_riesgos.md` | Terminada, sin aceptación. **Pendiente en Azure:** registrar los riesgos críticos y altos como work items `Riesgo` |
| HU-1.1.3 Plan de gestión de recursos y costos | `documentos/context/plan_gestion_recursos_costos.md` | Terminada, sin aceptación |
| HU-1.1.4 Cronograma del proyecto | `documentos/context/cronograma_proyecto.md` | Terminada, sin aceptación. **Pendiente en Azure:** Delivery Plan "Roadmap IDI-FR-05" con las fechas de las Features |
| HU-1.2.1 Especificación funcional validada | `docs/requisitos/validacion_especificacion.md` (sobre la especificación v6) | Terminada, sin validación del PO |
| HU-1.2.2 Mockups de las vistas | A cargo de Estudiante 2 | **Pendiente** |
| HU-1.2.3 Arquitectura, modelo de datos y selección del stack | `docs/arquitectura/` y 8 ADR técnicos | Terminada, sin aceptación |

---

## 2. Documentos y decisiones sometidos a aceptación

**Decisión del PO** (una por fila): **A** = Aceptado, **O** = Aceptado con observaciones, **N** = No aceptado.

### 2.1 Planeación y metodología (F1.1)

| Documento o decisión | Versión | Decisión | Observaciones |
|----------------------|:-------:|:--------:|---------------|
| Documento fundacional y de metodología | 2 | | |
| `ADR-0001` Scrum adaptado | — | | |
| `ADR-0002` Azure Boards y Azure Repos | — | | |
| `ADR-0003` GitFlow simplificado | — | | |
| `ADR-0014` Monorepo | — | | |
| `ADR-0018` Priorización MoSCoW y MVP | — | | |
| `ADR-0019` Documentación como código | — | | |
| `ADR-0020` Definition of Ready y Definition of Done | — | | |
| `ADR-0021` Control de cambios | — | | |
| Plan de gestión de riesgos (escala, apetito y riesgos críticos) | 1 | | |
| Plan de gestión de recursos y costos (escenarios y techo de $1.700.000) | 1 | | |
| Cronograma de replanificación y entrega el 2027-01-08 | 1 | | |

### 2.2 Especificación funcional (F1.2, escenario 1)

| Documento o decisión | Versión | Decisión | Observaciones |
|----------------------|:-------:|:--------:|---------------|
| Especificación funcional (29 vistas vigentes, 147 requisitos) | 6 | | |
| Informe de validación y textos propuestos para *Objetivo* y *Estados* (12 ventanas y 5 vistas) | 1 | | |
| Fechas límite para los puntos abiertos (`PA-xx`, sección 3 del informe) | 1 | | |

### 2.3 Arquitectura y stack (F1.2, escenario 3)

| Documento o decisión | Versión | Decisión | Observaciones |
|----------------------|:-------:|:--------:|---------------|
| Documento de arquitectura | 1 | | |
| Modelo de datos, agregación y retención | 1 | | |
| Análisis comparativo de stack, bróker y base de datos | 1 | | |
| `ADR-0004` Backend Python y FastAPI | — | | |
| `ADR-0005` Frontend Next.js (reutiliza el prototipo) | — | | |
| `ADR-0006` PostgreSQL con TimescaleDB | — | | |
| `ADR-0007` Bróker Mosquitto propio **(cambia `R-10`)** | — | | |
| `ADR-0008` Visualización con Recharts | — | | |
| `ADR-0009` Oracle *Always Free* con VPS de respaldo | — | | |
| `ADR-0010` Cola de tareas sobre PostgreSQL | — | | |
| `ADR-0016` Monolito modular | — | | |

> Los ADR técnicos se aceptan **como propuestas sujetas a su spike** (`SPK-01` a `SPK-05`): si el spike los contradice, se reemplazan con un ADR nuevo.

---

## 3. Decisión del Director como Product Owner

### 3.1 Decisiones que se le piden

| # | Decisión | Propuesta del equipo | Decisión |
|--:|----------|----------------------|----------|
| 1 | Fecha de entrega: viernes **2027-01-08** | Aprobar | |
| 2 | Recorte de alcance: *Should* y *Could* quedan fuera salvo capacidad; el primer administrador se crea por despliegue (`cronograma_proyecto.md` §3) | Aprobar | |
| 3 | Reutilizar la interfaz Next.js y cambiar solo la fuente de datos | Aprobar | |
| 4 | Bróker MQTT propio en lugar de administrado (cambia `R-10`) | Aprobar | |
| 5 | Fechas límite de los puntos abiertos que bloquean los Sprints 09 a 13 | Aprobar | |
| 6 | Quién opera la plataforma después del trabajo de grado y desde cuándo cuentan los 24 meses (`PC-06`, `PC-07`, `Q-09`) | Definir antes del 11 de diciembre | |
| 7 | Quién aporta la tarjeta para Oracle y quién guarda las credenciales de la cuenta del proyecto (`Q-40`) | Definir antes del 11 de diciembre | |
| 8 | Dedicación semanal de cada estudiante: 15 horas (`SP-01`, `Q-07`) | Confirmar | |
| 9 | Fecha del aval y de la presentación al comité (`HT-10`, `Q-08`) | Acordar antes del 11 de diciembre | |
| 10 | Aprobar un `GC-010` que registre los cambios de las decisiones 1, 4 y de los textos de la especificación | Aprobar | |

### 3.2 Validación de Features

| Feature | Decisión del PO (*Validada* / *Por validar*) | Observaciones |
|---------|:--------------------------------------------:|---------------|
| F1.1 | | |
| F1.2 | | |

### 3.3 Aceptación de las historias

*(Las historias aceptadas pasan de *Resolved* a *Closed*.)*

| Historia | Aceptada (sí / no) | Observaciones |
|----------|:------------------:|---------------|
| HU-1.1.1 | | |
| HU-1.1.2 | | |
| HU-1.1.3 | | |
| HU-1.1.4 | | |
| HU-1.2.1 | | |
| HU-1.2.3 | | |

---

## 4. Observaciones académicas del Director

*(Se redactan aparte de la sección 3, como evaluador del trabajo de grado, `RG-19`. Por ejemplo: calidad del sustento teórico, referencias, estructura del documento de tesis.)*

> …

---

## 5. Riesgos y cambios de alcance tratados

| Riesgo o cambio | Qué se decide |
|-----------------|---------------|
| `RC-01` El prototipo está lejos del plan (`cronograma_proyecto.md` §8) | |
| `RC-02` Capacidad reducida en diciembre y enero | |
| `RG-07` Alcance mayor que el tiempo | |
| Identificadores `RG-15` a `RG-17` duplicados entre documentos | |

---

## 6. Acuerdos y responsables

| Acuerdo | Responsable | Fecha límite |
|---------|-------------|--------------|
| Crear los Issues de los puntos abiertos en Azure Boards | Estudiantes | 2026-11-20 |
| Registrar los riesgos críticos y altos como work items `Riesgo` | Estudiante 1 | 2026-11-24 |
| Crear el Delivery Plan "Roadmap IDI-FR-05" con las fechas de las Features | Estudiante 1 | 2026-11-24 |
| Responder `PA-50` (contrato MQTT) | Ingeniería Electrónica | 2026-11-20 |
| Entregar los mockups de las vistas principales | Estudiante 2 | A fijar en la Review |
| Corregir `historias_usuario.md` (historias de V-29 y V-32) | Estudiantes | 2026-11-27 |
| Spikes `SPK-01` y `SPK-02` (Oracle y credenciales en Mosquitto) | Estudiantes | 2026-11-27 |

---

## 7. Versionado y cierre

- Si el PO acepta, se crea el tag `vX.Y.Z` (versionado semántico, `ADR-0003`) y se actualiza `CHANGELOG.md`.
- Este acta se copia a la Wiki en `Actas/Release-NN`.

## 8. Confirmaciones

| Rol | Confirmación (correo o firma) | Fecha |
|-----|-------------------------------|-------|
| Director (PO) | | |
| Estudiante 1 | | |
| Estudiante 2 | | |
