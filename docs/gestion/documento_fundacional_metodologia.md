# Documento fundacional y decisión de metodología

**Proyecto:** Plataforma web de monitoreo de calidad del aire con sensores de bajo costo (Rionegro) – macroproyecto **IDI-FR-05**, Universidad Católica de Oriente (UCO).
**Tipo de documento:** Project Charter y decisión de metodología (DOC-01).
**Versión:** 2 (propuesta, pendiente de aceptación del Product Owner).
**Fecha:** 2026-11-18.
**Historia que atiende:** *Como Desarrollador, quiero documentar el alcance, la metodología Scrum adaptada y las decisiones de proceso, para justificar teóricamente el ciclo de vida del software en la sustentación.*

**Relación con otros documentos**

| Documento | Relación |
|-----------|----------|
| `documentos/context/documento_fundacional.md` (v1, 2026-10-01) | Es el antecedente. Este documento **reúne y completa** su parte de alcance, restricciones, supuestos y metodología, y agrega la justificación teórica. La tabla de decisiones técnicas (`ADR-004` a `ADR-017`) sigue allí hasta que cada una pase a su archivo |
| `documentos/context/contextualizacion.md` (v11) | Fuente de objetivos, alcance, supuestos `S-xx` y restricciones `R-xx`. **Prevalece ante cualquier diferencia** |
| `documentos/context/contexto_azure_devops.md` | Configuración de Azure DevOps |
| `documentos/context/gestion_cambios.md` | Registro de cambios `GC-xxx` |
| `docs/adr/` | Un archivo por decisión de proceso, con su justificación citada |
| `documentos/context/plan_gestion_riesgos.md`, `plan_gestion_recursos_costos.md`, `cronograma_proyecto.md` | Planes de gestión derivados de este documento |

---

## 1. Propósito

Dejar por escrito, en un solo documento que el Product Owner (PO) pueda revisar y aceptar:

1. **Qué** se va a construir y qué no (alcance), bajo qué condiciones (restricciones y supuestos).
2. **Cómo** se trabaja (metodología Scrum adaptada) y **por qué** es la adecuada para este proyecto, con fuentes citadas.
3. **Qué decisiones de proceso** se tomaron, cada una con su ADR.
4. **Cómo queda registrada** la aceptación.

Cumple el objetivo específico 1: definir las etapas del ciclo de vida y los artefactos de cada una.

---

## 2. Contexto y objetivos

**Producto:** plataforma web que recibe por MQTT, valida, almacena, visualiza y exporta datos de una red de estaciones IoT de calidad del aire con sensores de bajo costo, e incluye un **módulo de calibración** de sensores mediante modelos de aprendizaje automático. Es producto de los objetivos específicos 2 y 3 del macroproyecto.

**Contexto académico:** trabajo de grado conjunto de dos estudiantes de Ingeniería de Sistemas, que trabajan como auxiliares de investigación.

**Objetivo general** (`contextualizacion.md` §2.1): desarrollar una plataforma web y una metodología de calibración y validación en campo, aplicando el ciclo de vida del software, que reciba, valide, almacene, compare, calibre y visualice la información de la red de sensores del macroproyecto.

| # | Objetivo específico | Criterio verificable |
|--:|---------------------|----------------------|
| 1 | Definir las etapas del ciclo de vida y los artefactos de cada una | Documento de etapas y artefactos aprobado por el director (este documento y sus ADR) |
| 2 | Integración por MQTT con contrato configurable por estación; recibir, validar y almacenar datos reales y simulados | Simulador y, si hay, una estación real publican cada 30 s; se rechazan los mensajes inválidos; se detectan huecos y desconexiones |
| 3 | Desplegar la plataforma con visualización y exportación abiertas y estrategia de operación, seguridad y respaldo a 24 meses dentro de $2.000.000 COP | Despliegue en Oracle Cloud, respaldos probados, consulta y descarga sin sesión, documento de operación con proyección de costos |
| 4 | Metodología de calibración integrada como módulo para administradores | Con al menos una variable, un administrador entrena los modelos mínimos con datos de 2 o más estaciones, obtiene la gráfica con R² y descarga el modelo |

---

## 3. Alcance

El detalle completo (viñetas por funcionalidad) está en `contextualizacion.md` §3.1 y §3.2 y en la especificación funcional. Aquí se resume por bloques.

### 3.1 Incluye

| Bloque | Qué incluye |
|--------|-------------|
| **Gestión y documentación** | Cronograma, plan de gestión de riesgos, plan de recursos y costos (con variación de costos al agregar estaciones, sensores o variables); levantamiento y validación de requisitos; arquitectura, modelo de datos, contrato de integración, manual de despliegue y de usuario; documentación de la metodología de calibración |
| **Recepción y almacenamiento** | Contrato MQTT (bróker, tópicos, mensaje JSON configurable por estación, credenciales por estación, mensajes inválidos); validación de datos y de la marca de tiempo; detección de huecos y desconexiones (estado *Sin datos*); suspensión de la escucha de estaciones deshabilitadas, ocultas o eliminadas; almacenamiento histórico; **simulador de estaciones** |
| **Consulta pública (sin sesión)** | Mapa coloreado por nivel de alerta, listado y detalle de estaciones, gráficos, comparación entre sensores y tablas; correo de contacto |
| **Exportación** | Archivos CSV y JSON con *captcha*, límites por IP, retención de 12 horas y solo el último archivo por persona; no se exportan datos de estaciones ocultas o eliminadas |
| **Administración** | Inicio de sesión de administradores; gestión de administradores con activación por correo; crear, editar, habilitar, deshabilitar, ocultar y eliminar estaciones; catálogo de sensores; formato del mensaje MQTT y credenciales; estados automáticos; alertas; configuración |
| **Módulo de calibración** (solo administradores) | Selección de datos de 2 o más estaciones; emparejamiento por minuto; entrenamiento y comparación de modelos (RLM, ANN, otros por definir); gráfica con datos crudos, calibrados y R²; descarga del modelo elegido (`.keras` para ANN; formato de los demás por definir) |
| **Calidad, despliegue y cierre** | Atributos de calidad; seguridad; plan de pruebas y ejecución; despliegue en Oracle Cloud (Always Free); respaldos y monitoreo básico; transferencia de conocimiento y de la cuenta del proyecto |

### 3.2 No incluye

- Diseño, construcción, instalación o mantenimiento de las estaciones, sus sensores y su calibración física; firmware y reloj de las estaciones (Ingeniería Electrónica).
- LoRa y su retransmisión; conectividad de las estaciones; compra de hardware.
- Reenvío de datos tras una desconexión (la pérdida se acepta) e interpolación de datos faltantes.
- Análisis científico de los datos o conclusiones sobre la calidad del aire; validación de la referencia de calibración (la decide el investigador).
- Aplicar modelos a los datos de la plataforma, mostrar o descargar datos calibrados, guardar modelos o historial de calibraciones.
- Índice de Calidad del Aire (ICA), datos de microplásticos, informes (PDF o resúmenes), integración con redes externas (SIATA, CORNARE).
- Cuentas de visitantes y PQRS; aplicaciones móviles nativas; notificaciones por correo o *push* de las alertas.
- Los objetivos del macroproyecto distintos del 2 y el 3.
- Soporte evolutivo posterior a la entrega, salvo lo acordado en el plan de operación.

### 3.3 Producto mínimo (MVP)

La prioridad de funcionalidades usa **MoSCoW** (`ADR-0018`). La lista vigente de *Must*, *Should*, *Could* y *Won't*, con la fecha de entrega **2027-01-08**, está en `cronograma_proyecto.md` §3. El PO decide los recortes.

---

## 4. Restricciones (`R-01` a `R-11`)

Fuente: `contextualizacion.md` §3.4.

| ID | Tipo | Restricción | Efecto en el proyecto |
|----|------|-------------|------------------------|
| `R-01` | Presupuesto | $2.000.000 COP para 24 meses (≈ $83.000/mes) para toda la operación | Pila tecnológica de costo mínimo; plan de costos y reserva (`plan_gestion_recursos_costos.md`) |
| `R-02` | Tiempo de operación | Disponible 24 meses desde la puesta en producción; los estudiantes no estarán todo ese periodo | Plan de operación y transferencia; responsable por definir (`PC-06`) |
| `R-03` | Tiempo de desarrollo | Ajustado al calendario académico (fechas por definir, `PC-12`) | Sprints cortos, MVP y fecha de entrega fija |
| `R-04` | Equipo | Dos estudiantes con dedicación parcial | Scrum adaptado a 2 personas; capacidad limitada (`ADR-0001`) |
| `R-05` | Alcance | Solo los objetivos específicos 2 y 3 del macroproyecto, con 5 estaciones WiFi en la primera fase | Delimita el alcance (sección 3) |
| `R-06` | Dependencia | Depende de Electrónica (estaciones) y de Ambiental (umbrales, calibración) | Simulador; Issues con fecha límite y propuesta por defecto |
| `R-07` | Hardware | Datos indicativos de sensores de bajo costo, aun calibrados | Aviso visible de datos indicativos |
| `R-08` | Normativa | Ley 1581 de 2012; licencia y cita definidas por el área legal | Anonimización de cuentas; términos y política de datos |
| `R-09` | Idioma y zona horaria | Interfaz en español; UTC−5 | Almacenar en UTC y mostrar en `America/Bogota` |
| `R-10` | Protocolo | Recepción de datos por MQTT mediante un bróker | Contrato MQTT. *Ver nota de la sección 10* |
| `R-11` | Infraestructura | Sin servidores de la Universidad: Oracle Cloud *Always Free*; el dominio pertenece a un docente | Contenedores portables; acuerdo con el dueño del dominio |

---

## 5. Supuestos

Fuente: `contextualizacion.md` §3.3. Si alguno deja de cumplirse, se revisa el alcance, el cronograma o el presupuesto.

| ID | Supuesto | Si falla |
|----|----------|----------|
| `S-01` | Las 5 estaciones podrán conectarse por WiFi y publicar según el contrato | Integración con datos reales fuera de la entrega |
| `S-02` | Electrónica adapta el firmware y define el reloj con sincronización (por ejemplo NTP) | Marcas de tiempo corregidas con la hora de recepción (`RG-16` de la contextualización) |
| `S-03` | Mientras no haya estaciones reales se usan datos simulados y el paso a datos reales no exige cambios | Retrabajo de integración |
| `S-04` | Sensores iniciales AM2305B, Winsen ZPHS01B y Honeywell HPMA115S0; los nuevos se registran desde el catálogo sin cambiar código | Cambios en el catálogo y los formatos |
| `S-05` | Los investigadores definen umbrales, niveles, colores y criterios de anomalía | Se aplica una propuesta por defecto avalada por el director |
| `S-06` | Los investigadores validan requisitos, mockups y entregas parciales con la frecuencia acordada | Retraso en la aceptación |
| `S-07` | 5 estaciones, un mensaje cada 30 s; fases posteriores del orden de unidades o pocas decenas | Revisar volumen y costos |
| `S-08` | El presupuesto cubre la operación y **no** el trabajo de los estudiantes | — |
| `S-09` | La capa gratuita de Oracle alcanza y existe un bróker compatible con el presupuesto | Pasar a la alternativa (VPS) |
| `S-10` | La Universidad define la licencia y los documentos legales antes del despliegue | Retraso del despliegue público |
| `S-11` | El investigador decide los datos de calibración y asume la calidad de la referencia; hay datos de al menos 2 estaciones | Módulo de calibración sin validación |
| `S-12` | El entrenamiento cabe en los recursos de la máquina de Oracle | Reducir modelos o mover el entrenamiento |
| `S-13` | Las estaciones caseras publican por MQTT y su formato se describe con la configuración por estación | Ajustar el formato |

**Supuestos de proceso** (propios de este documento; no están en la contextualización):

| ID | Supuesto | Estado |
|----|----------|--------|
| `SP-01` | Cada estudiante dedica 15 horas semanales, de las que 3 son eventos de Scrum | Por confirmar |
| `SP-02` | El Director es el único Product Owner (`GC-006`) y acepta incrementos por escrito en cada Review | Aceptado |
| `SP-03` | El PO separa su decisión como PO de su decisión como evaluador académico (`RG-19`) | Propuesto |
| `SP-04` | Los festivos del calendario colombiano y la época de fin de año reducen la capacidad entre el 21 de diciembre y el 3 de enero | Supuesto; confirmar |

---

## 6. Interesados y roles

| Persona | Rol en el proyecto | Rol en Scrum |
|---------|--------------------|--------------|
| Estudiante 1 | Developer y Tester | Developer y Scrum Master |
| Estudiante 2 | Developer y Tester | Developer |
| Director del proyecto | Tutor del trabajo de grado, revisor de cada etapa y responsable del aval ante el comité | **Product Owner** |
| Investigador de Ingeniería Ambiental | Define umbrales, anomalías y criterios de calibración | Stakeholder consultado |
| Ingeniería Electrónica | Estaciones, firmware, reloj y contrato MQTT | Stakeholder externo |
| Propietario del dominio (docente) | Subdominio y DNS | Stakeholder externo |
| Administradores de la plataforma | Operan la plataforma | Usuarios |
| Ciudadanía de Rionegro | Consulta pública | Usuarios |
| Universidad (área legal) | Licencia y documentos legales | Stakeholder |

Matriz de responsabilidades (RACI) completa en `documento_fundacional.md` §1.2. **Regla para Ambiental:** se le consulta solo por Issues concretos con fecha límite; si no responde, se aplica una propuesta por defecto avalada por el director.

---

## 7. Metodología y justificación del ciclo de vida

### 7.1 Decisión

**Scrum adaptado** a un equipo de dos developers, con Sprints de 1 semana y Releases cada 2 Sprints, ejecutado con la **plantilla Agile** de Azure DevOps. Es una decisión de proceso con ADR propio: [`ADR-0001`](../adr/0001-metodologia-scrum-adaptado.md).

### 7.2 Por qué un ciclo de vida iterativo e incremental

Boehm y Turner (2003) proponen evaluar el proyecto en cinco dimensiones antes de elegir entre un enfoque ágil y uno basado en planes. La valoración del proyecto es la siguiente:

| Dimensión | Situación del proyecto | Tiende a |
|-----------|-----------------------|----------|
| **Tamaño** | 2 personas | Ágil |
| **Criticidad** | Baja: datos indicativos de sensores de bajo costo; ninguna decisión de seguridad depende de la plataforma (`R-07`) | Ágil |
| **Dinamismo** | Alto: múltiples puntos abiertos y requisitos que cambiaron en varias reuniones (`GC-001` a `GC-006` y siguientes) | Ágil |
| **Personal** | Estudiantes de pregrado con apoyo del director y los investigadores | *Evaluación cualitativa de los autores; discutir en la sustentación* |
| **Cultura** | Entorno académico con reuniones semanales y tolerancia al cambio | *Evaluación cualitativa de los autores; discutir en la sustentación* |

Tres de las cinco dimensiones están respaldadas por evidencia del repositorio (tamaño, criticidad y dinamismo) y apuntan al mismo lado. Las dos restantes son valoraciones de los autores.

**Etapas del ciclo de vida** (`contextualizacion.md` §5): planeación, requerimientos, diseño, desarrollo, pruebas, despliegue, y operación y cierre. En el proyecto no se ejecutan en cascada, sino en dos fases:

1. **Fase 1 (1 de septiembre al 4 de octubre): ingeniería y planeación.** Alcance, requisitos, arquitectura inicial y planes de gestión: la **línea base de planeación**.
2. **Fase 2: desarrollo incremental.** Planeación, diseño, desarrollo y pruebas se repiten en cada Sprint; el despliegue ocurre en cada Release en el entorno `pruebas` y se llega a producción al cierre. Cronograma vigente en `cronograma_proyecto.md` (entrega el **2027-01-08**).

Es un enfoque **híbrido**: planeación inicial acotada y construcción iterativa. El marco de referencia de procesos del ciclo de vida es ISO/IEC/IEEE 12207:2017; este proyecto toma de él solo los procesos que alguien necesita (principio de documentación suficiente, `ADR-0019`).

### 7.3 Por qué Scrum

| Criterio | Cascada o en V | **Scrum adaptado** | Kanban puro | CMMI |
|----------|:--------------:|:------------------:|:-----------:|:----:|
| Absorbe requisitos abiertos | No | **Sí** | Sí | Parcial |
| Ritmo de revisión con el PO | Bajo | **Cada semana** | Bajo | Bajo |
| Evidencia por etapa para la sustentación | Alta | **Alta (Review, acta, incremento)** | Baja | Alta |
| Carga de proceso para 2 personas | Media | **Baja** | Baja | **Alta** |
| Se puede trabajar sin estaciones reales (simulador) | Difícil | **Sí** | Sí | Difícil |

**Fuentes de la justificación** (detalle y contraargumentos en el ADR):

- Scrum es un marco ligero con Sprints de un mes o menos (Schwaber y Sutherland, 2020); se usa en equipos pequeños (Rising y Janoff, 2000) y debe adoptarse con criterio según el contexto (Boehm, 2002).
- Revisiones de la evidencia empírica sobre desarrollo ágil: Dybå y Dingsøyr (2008); Dingsøyr et al. (2012); Serrador y Pinto (2015).
- El límite de trabajo en curso proviene de Kanban (Anderson, 2010; Kniberg y Skarin, 2010).
- CMMI se descarta por la sobrecarga de proceso (CMMI Product Team, 2010).

### 7.4 Adaptaciones frente a Scrum puro

Para la sustentación conviene declarar **dónde y por qué** el proyecto se aparta de la guía de Scrum:

| Elemento | Scrum puro | En este proyecto | Razón | Riesgo |
|----------|-----------|------------------|-------|--------|
| Equipo | Scrum Master, PO y Developers como roles separados | El Scrum Master es también Developer | Solo hay dos estudiantes | Menos tiempo de desarrollo |
| Product Owner | Una persona con conocimiento del negocio | El Director, que además evalúa académicamente | Es quien conoce el macroproyecto | Mezcla de aceptación y evaluación (`RG-19`) |
| Release | No es un evento de Scrum | Cada 2 Sprints, con tag y acta | Hace visibles los hitos del trabajo de grado | Ceremonia adicional |
| Dedicación | Equipo dedicado | Parcial, unas 15 h por semana por persona | Condición de auxiliares de investigación | Velocidad baja y variable |
| Kanban en el Sprint | No obligatorio | Límite de 2 historias en desarrollo y 2 en revisión | Evita arrastrar historias | — |
| DoR | No existe en la guía | Se usa (`ADR-0020`) | Calidad de las historias | Burocracia |
| Plazo | Producto abierto | Fecha fija de entrega | Calendario académico | El alcance varía, no la fecha (`ADR-0018`) |

### 7.5 Parámetros, cadencia y artefactos

| Parámetro | Valor |
|-----------|-------|
| Sprint | 1 semana (lunes a domingo; se trabaja de lunes a viernes) |
| Release | Cada 2 Sprints |
| Sprint Planning | Lunes (martes si es festivo), ≤ 1,5 h |
| Daily Scrum | 15 min, puede ser asíncrono |
| Refinamiento | Miércoles, 45 min |
| Sprint Review | Viernes, 30 a 45 min, con el PO. Cada 2 Sprints es la revisión del Release |
| Retrospectiva | Viernes, 30 min |
| Límite de trabajo en curso | 2 en *En desarrollo* y 2 en *En revisión de código* |

**Artefactos:** Product Backlog (Azure Boards: épicas → features → historias), Sprint Backlog, Incremento desplegado en `pruebas`, DoR y DoD (`ADR-0020`), registro de riesgos (`RG-xx`), registro de puntos abiertos (`PA-xx`, `PC-xx`), registro de decisiones (`docs/adr`), registro de cambios (`GC-xxx`), actas, tablero de seguimiento y matriz de trazabilidad. Mapa documental completo en `documento_fundacional.md` §4.2.

### 7.6 Control de cambios y alcance

- Los cambios de alcance siguen el flujo del `ADR-0021` y la prioridad MoSCoW del `ADR-0018`.
- La replanificación del 18 de noviembre de 2026 (entrega el 8 de enero de 2027) **no cambia la metodología**; cambia las fechas y el recorte de alcance.

---

## 8. Decisiones de proceso (ADR)

Cada decisión de proceso tiene un archivo en `docs/adr/` con su justificación citada (criterio 2 de la historia).

| ID | Decisión | Estado | Justificación principal (fuentes) | Archivo |
|----|----------|--------|-----------------------------------|---------|
| `ADR-0001` | Scrum adaptado con plantilla Agile, Sprints de 1 semana y Releases cada 2 | Aceptada | Boehm y Turner (2003); Schwaber y Sutherland (2020); Rising y Janoff (2000); Dybå y Dingsøyr (2008); Anderson (2010) | [0001](../adr/0001-metodologia-scrum-adaptado.md) |
| `ADR-0002` | Azure Boards y Azure Repos (privado) | Aceptada | Trazabilidad con ISO/IEC/IEEE 29148:2018; Humble y Farley (2010); documentación de Azure DevOps | [0002](../adr/0002-azure-boards-y-azure-repos.md) |
| `ADR-0003` | GitFlow simplificado | Propuesta | Driessen (2010); Humble y Farley (2010); SemVer | [0003](../adr/0003-gitflow-simplificado.md) |
| `ADR-0014` | Monorepo | Propuesta | Humble y Farley (2010); escala del proyecto | [0014](../adr/0014-monorepo.md) |
| `ADR-0018` | Priorización MoSCoW y MVP | Propuesta | Clegg y Barker (1994); Schwaber y Sutherland (2020); Reinertsen (2009) | [0018](../adr/0018-priorizacion-moscow-y-mvp.md) |
| `ADR-0019` | Documentación como código y registro de decisiones | Propuesta | Nygard (2011); Ambler (2002); Rüping (2003); Gentle (2017) | [0019](../adr/0019-documentacion-como-codigo-y-registro-de-decisiones.md) |
| `ADR-0020` | Definition of Ready y Definition of Done | Propuesta | Schwaber y Sutherland (2020); Wake (2003); Cohn (2004); Humble y Farley (2010) | [0020](../adr/0020-definition-of-ready-y-definition-of-done.md) |
| `ADR-0021` | Control de cambios del alcance, requisitos y documentos | Propuesta | ISO/IEC/IEEE 29148:2018; Schwaber y Sutherland (2020); Preston-Werner (SemVer) | [0021](../adr/0021-control-de-cambios-de-alcance-y-documentos.md) |

**Numeración.** Los archivos usan cuatro dígitos (`ADR-0001`); los documentos anteriores usan tres (`ADR-001`). Son las mismas decisiones: `ADR-0001` = `ADR-001`, `ADR-0002` = `ADR-002`, `ADR-0003` = `ADR-003`, `ADR-0014` = `ADR-014`. `ADR-0018` a `ADR-0021` son nuevos y se agregan al registro del documento fundacional original.

Las decisiones **técnicas** (`ADR-004` a `ADR-013`, `ADR-015` a `ADR-017`: backend, frontend, base de datos, bróker, despliegue, etc.) se siguen decidiendo en los spikes `SPK-01` a `SPK-07`; cada una tendrá su archivo en `docs/adr/` al decidirse.

---

## 9. Aceptación y registro

**Cuándo.** La aceptación la da el PO (el Director) en la **Sprint Review** que le toque cerrar el Release en curso. Con el cronograma vigente, la primera ocasión es la Review del **viernes 2026-11-20** (`HT-03r`: cronograma y MVP aprobados). El número del Release se confirma al registrar el acta.

**Dónde.** En la Wiki de Azure DevOps, página `Actas/Release-NN`, con el formato siguiente. La plantilla es [`plantilla_acta_release.md`](plantilla_acta_release.md).

**Qué se registra** (criterio 3 de la historia):

| Campo | Contenido |
|-------|-----------|
| Documento aceptado | `documento_fundacional_metodologia.md`, versión 2 |
| ADR aceptados | `ADR-0001`, `ADR-0002`, `ADR-0003`, `ADR-0014`, `ADR-0018`, `ADR-0019`, `ADR-0020`, `ADR-0021` (marcar cuáles pasan a *Aceptada*) |
| Decisión del PO | Aceptado / Aceptado con observaciones / No aceptado |
| Observaciones académicas | Separadas de la decisión como PO (`RG-19`) |
| Fecha y asistentes | — |

**Estado actual:** *Pendiente.* Este documento no se considera aceptado hasta que el acta esté registrada. Cuando eso ocurra, se actualiza el estado de los ADR y la fila correspondiente del registro de decisiones.

---

## 10. Inconsistencias detectadas en los documentos de contexto

Al reunir las fuentes se encontraron estas diferencias. **No se corrigieron** porque corresponden a otros documentos controlados; deben pasar por `gestion_cambios.md`.

| # | Hallazgo | Documentos | Sugerencia |
|--:|----------|------------|------------|
| 1 | Los objetivos específicos son 4 en `contextualizacion.md` §2.2, pero `documento_fundacional.md` cita `OE1` a `OE6` | Fundacional v1 y contextualización v11 | Actualizar el fundacional con la numeración vigente |
| 2 | `R-10` dice "bróker administrado", mientras el fundacional propone **Mosquitto propio** como candidato principal | `contextualizacion.md` y `documento_fundacional.md` §8.4 | Decidir en `SPK-02` y ajustar `R-10` |
| 3 | `RG-15` a `RG-17` tienen significados distintos en la contextualización y en el fundacional | Ambos | Renumerar un grupo |
| 4 | El fundacional menciona 27 vistas y la contextualización 29 vigentes | Ambos | Actualizar el fundacional |
| 5 | El fundacional v1 fija la entrega el 29 de noviembre de 2026 y la fecha vigente es el 8 de enero de 2027 | `documento_fundacional.md` §7 | Registrar `GC-xxx` y remitir a `cronograma_proyecto.md` |
| 6 | La pila del fundacional (React + Vite, FastAPI, TimescaleDB, MQTT propio) difiere del prototipo del repositorio (Next.js, proveedores externos) | `documento_fundacional.md` §0.1 y repositorio | Resolver con el `ADR` de reutilización previsto en el Sprint 08 |

---

## 11. Trazabilidad con la historia de usuario

| # | Criterio de aceptación | Dónde se cumple |
|--:|------------------------|-----------------|
| 1 | Contiene alcance, restricciones (`R-01` a `R-11`), supuestos, metodología y ADR de proceso | Secciones 3, 4, 5, 7 y 8 |
| 2 | Cada decisión de proceso tiene un ADR en `/docs/adr` con su justificación citada | Sección 8 y carpeta `docs/adr/` (8 ADR) |
| 3 | La aceptación del PO queda registrada en el acta del Release | Sección 9 y plantilla del acta. **Pendiente del acta real** |

---

## 12. Referencias

*Verificar paginación y ediciones al pasar estas referencias a la memoria del trabajo de grado.*

- Ambler, S. W. (2002). *Agile Modeling: Effective Practices for Extreme Programming and the Unified Process*. Wiley.
- Anderson, D. J. (2010). *Kanban: Successful Evolutionary Change for Your Technology Business*. Blue Hole Press.
- Boehm, B. (2002). Get ready for agile methods, with care. *IEEE Computer*, 35(1), 64–69.
- Boehm, B., y Turner, R. (2003). *Balancing Agility and Discipline: A Guide for the Perplexed*. Addison-Wesley.
- Clegg, D., y Barker, R. (1994). *Case Method Fast-Track: A RAD Approach*. Addison-Wesley.
- CMMI Product Team (2010). *CMMI for Development, Version 1.3*. Software Engineering Institute, Carnegie Mellon University.
- Cohn, M. (2004). *User Stories Applied: For Agile Software Development*. Addison-Wesley.
- Dingsøyr, T., Nerur, S., Balijepally, V., y Moe, N. B. (2012). A decade of agile methodologies: Towards explaining agile software development. *Journal of Systems and Software*, 85(6), 1213–1221.
- Driessen, V. (2010). *A successful Git branching model*. nvie.com.
- Dybå, T., y Dingsøyr, T. (2008). Empirical studies of agile software development: A systematic review. *Information and Software Technology*, 50(9–10), 833–859.
- Gentle, A. (2017). *Docs Like Code*. Lulu.
- Humble, J., y Farley, D. (2010). *Continuous Delivery*. Addison-Wesley.
- ISO/IEC/IEEE 12207:2017. *Systems and software engineering — Software life cycle processes*.
- ISO/IEC/IEEE 29148:2018. *Systems and software engineering — Life cycle processes — Requirements engineering*.
- Kniberg, H., y Skarin, M. (2010). *Kanban and Scrum: Making the Most of Both*. InfoQ.
- Nygard, M. (2011). *Documenting Architecture Decisions*. Cognitect (blog).
- Preston-Werner, T. *Semantic Versioning 2.0.0*. semver.org.
- Reinertsen, D. G. (2009). *The Principles of Product Development Flow*. Celeritas.
- Rising, L., y Janoff, N. S. (2000). The Scrum software development process for small teams. *IEEE Software*, 17(3), 26–32.
- Rüping, A. (2003). *Agile Documentation: A Pattern Guide to Producing Lightweight Documents for Software Projects*. Wiley.
- Schwaber, K., y Sutherland, J. (2020). *The Scrum Guide*. scrumguides.org.
- Serrador, P., y Pinto, J. K. (2015). Does Agile work? A quantitative analysis of agile project success. *International Journal of Project Management*, 33(5), 1040–1051.
- Wake, B. (2003). *INVEST in Good Stories, and SMART Tasks*. XP123.
- Microsoft Learn. Documentación de Azure DevOps (procesos, proceso heredado, iteraciones, Delivery Plans, políticas de rama, enlace de work items con commits y PR).
- Olivier Lacan. *Keep a Changelog*. keepachangelog.com.
