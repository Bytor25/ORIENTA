# Validación de la especificación funcional

**Proyecto:** Plataforma web de monitoreo de calidad del aire con sensores de bajo costo (IDI-FR-05).
**Historia:** HU-1.2.1 *Especificación funcional validada* (DOC-03, `PC-21`).
**Documento validado:** `documentos/context/plataforma_web_descripcion.md`, **versión 6**.
**Versión de este informe:** 1 (propuesta, pendiente de la validación del PO).
**Fecha:** 2026-11-18.
**Cómo se hizo:** revisión del texto de la especificación con un script de verificación (estructura por vista, unicidad y referencias de identificadores) y lectura de los puntos abiertos, de `gestion_cambios.md` y de `consolidado_pendientes.md`.

> **Alcance de este informe.** Verifica que la especificación esté **completa y consistente**. **No valida su contenido**: confirmar que las vistas y los requisitos reflejan lo que necesita el investigador es una decisión del PO (escenario 1 de la Feature F1.2). Por eso la sección 6 queda sin firmar.

---

## 1. Resultado

| Criterio de aceptación | Resultado | Dónde |
|------------------------|-----------|-------|
| 1. Cada vista `V-xx` tiene objetivo, estructura, estados y requisitos con ID | **Cumple en 15 de 29 vistas.** Las otras 14 tienen brechas menores y fáciles de cerrar (12 ventanas sin la línea *Objetivo* y 5 vistas sin *Estados*; hay solapamiento) | Sección 2 y propuesta de texto en la sección 5 |
| 2. Un cambio aprobado se registra en `gestion_cambios.md` con su `GC-xxx` | **Cumple para el historial.** La cadena de versiones 3 → 4 → 5 → 6 está registrada de forma continua. Los cambios propuestos en este informe necesitan un `GC-010` | Sección 4 |
| 3. Un `PA-xx` abierto que bloquea una historia tiene un Issue con responsable y fecha límite | **No se puede confirmar desde el repositorio.** Hay 21 puntos abiertos o parciales; se propone el Issue de cada uno con responsable y fecha, para crearlo o verificarlo en Azure Boards | Sección 3 |

**Otros hallazgos**

- Los 147 requisitos funcionales y los 7 globales tienen identificador único y no hay referencias rotas (sección 2.2).
- `historias_usuario.md` mantiene historias de vistas que la especificación **ya retiró** (V-29 y V-32): hay que corregirlas (sección 2.3).
- `consolidado_pendientes.md` se hizo sobre la versión 5 de la especificación y varias preguntas ya tienen respuesta (sección 2.3).

---

## 2. Criterio 1: verificación de las vistas

### 2.1 Estructura de cada vista

Se verifica que cada vista tenga: **Objetivo** (o **Tipo**, en las ventanas), **Estructura**, **Estados de la vista** y una tabla de requisitos con identificador `RF-xx`.

Leyenda: ✔ presente · ◐ presente con otro nombre (**Tipo** en lugar de **Objetivo**) · ✘ ausente.

| Vista | Título | Objetivo | Estructura | Estados | Requisitos | Observación |
|-------|--------|:--------:|:----------:|:-------:|-----------:|-------------|
| V-01 | Inicio de sesión | ✔ | ✔ | ✔ | 7 (`RF-02` a `RF-09`) | Completa |
| V-02 | Mapa principal | ✔ | ✔ | ✔ | 6 (`RF-10` a `RF-15`) | Completa. Detalle del color pendiente en `PA-56` |
| V-03 | Listado de estaciones | ✔ | ✔ | ✔ | 10 (`RF-20` a `RF-29`) | Completa |
| V-04 | Detalle de estación | ✔ | ✔ | ✔ | 8 (`RF-30` a `RF-37`) | Completa |
| V-05 | Generación de archivos | ◐ | ✔ | ✔ | 8 (`RF-40` a `RF-49`) | Vista principal pública sin línea *Objetivo* |
| V-06 | Edición de estación | ◐ | ✔ | ✘ | 3 (`RF-50` a `RF-52`) | Sin objetivo ni estados |
| V-07 | Habilitar, deshabilitar y mostrar | ◐ | ✔ | ✘ | 6 (`RF-60` a `RF-65`) | Sin objetivo ni estados; la estructura se describe por acción |
| V-08 | Eliminación de estación | ◐ | ✔ | ✔ | 4 (`RF-70` a `RF-73`) | Sin objetivo |
| V-10 | Recuperación de contraseña | ✔ | ✔ | ✔ | 6 (`RF-90` a `RF-95`) | Completa |
| V-11 | Perfil | ✔ | ✔ | ✘ | 2 (`RF-100`, `RF-101`) | Sin estados |
| V-12 | Edición de perfil | ◐ | ✔ | ✔ | 3 (`RF-110` a `RF-112`) | Sin objetivo |
| V-13 | Registro de administrador | ✔ | ✔ | ✔ | 4 (`RF-120` a `RF-125`) | Completa |
| V-14 | Crear estación | ◐ | ✔ | ✘ | 7 (`RF-130` a `RF-136`) | Sin objetivo ni estados; tipo "por definir" |
| V-15 | Configuración | ✔ | ✔ | ✔ | 5 (`RF-140` a `RF-144`) | Completa |
| V-16 | Alertas | ✔ | ✔ | ✔ | 9 (`RF-150` a `RF-158`) | Completa |
| V-17 | Detalle de alerta | ✔ | ✔ | ✘ | 5 (`RF-160` a `RF-164`) | Sin estados |
| V-18 | Estaciones eliminadas | ✔ | ✔ | ✔ | 2 (`RF-170`, `RF-171`) | Completa. Acceso en `PA-44` |
| V-19 | Eliminación de cuenta | ◐ | ✔ | ✔ | 3 (`RF-180` a `RF-183`) | Sin objetivo |
| V-21 | Restablecer contraseña (con sesión) | ◐ | ✔ | ✔ | 2 (`RF-200` a `RF-202`) | Sin objetivo |
| V-25 | Catálogo de sensores | ✔ | ✔ | ✔ | 5 (`RF-240` a `RF-244`) | Completa |
| V-26 | Sensores de la estación | ◐ | ✔ | ✔ | 4 (`RF-250` a `RF-253`) | Sin objetivo |
| V-27 | Formatos del mensaje MQTT | ✔ | ✔ | ✔ | 7 (`RF-260` a `RF-266`) | Completa |
| V-28 | Regenerar credenciales | ◐ | ✔ | ✔ | 4 (`RF-270` a `RF-273`) | Sin objetivo |
| V-30 | Calibración de sensores | ✔ | ✔ | ✔ | 8 (`RF-290` a `RF-297`) | Completa, marcada *preliminar* (`PA-52`, `PA-54`) |
| V-31 | Estimación de variables | ✔ | ✔ | ✔ | 5 (`RF-300` a `RF-304`) | Completa, **por confirmar** si sigue en el alcance (`PA-52`) |
| V-33 | Administradores | ✔ | ✔ | ✔ | 4 (`RF-320` a `RF-323`) | Completa |
| V-34 | Edición de administrador | ◐ | ✔ | ✔ | 3 (`RF-330` a `RF-332`) | Sin objetivo |
| V-35 | Eliminación de administrador | ◐ | ✔ | ✔ | 3 (`RF-340` a `RF-342`) | Sin objetivo |
| V-36 | Activación de cuenta | ✔ | ✔ | ✔ | 4 (`RF-350` a `RF-353`) | Completa |
| V-29, V-32 | Fuentes de referencia; Modelos | — | — | — | — | **Retiradas** (`PA-55`, `RN-35`); no se evalúan |

**Resumen**

| Resultado | Vistas |
|-----------|-------:|
| Vistas vigentes | 29 |
| Con objetivo, estructura, estados y requisitos (cumplen) | **15** |
| Sin la línea *Objetivo* (usan *Tipo*) | 12 |
| Sin estados | 5 |
| Con alguna brecha (sin objetivo, sin estados, o ambas) | 14 |

Las 14 brechas son de **forma**, no de contenido: el propósito de cada ventana se deduce de su título y de su descripción *Tipo*, y todas tienen estructura y requisitos con ID. La sección 5 propone el texto para cerrarlas.

### 2.2 Integridad de los identificadores

| Verificación | Resultado |
|--------------|-----------|
| Requisitos funcionales (`RF-xx`) | 147, **sin duplicados**; sumados a los 7 globales (`RF-G01` a `RF-G07`) hacen 154 |
| Numeración de `RF` por vista | Coherente con la convención (la decena indica la vista); los saltos corresponden a requisitos retirados |
| Reglas de negocio (`RN`), no funcionales (`RNF`), componentes (`C`) y vistas (`V`) citados en el texto | Todos están definidos |
| Puntos abiertos (`PA-01` a `PA-56`) | 56 definidos |
| Referencias a identificadores no definidos | 6, **todas explicables**: `RF-39` y `RF-109` son ejemplos de la regla de numeración; `RF-280` a `RF-284` y `RF-310` a `RF-314` son los rangos de las vistas retiradas V-29 y V-32 |

**No hay referencias rotas.**

### 2.3 Inconsistencias con otros documentos

| # | Hallazgo | Detalle | Propuesta |
|--:|----------|---------|-----------|
| 1 | **Historias de vistas retiradas** | `historias_usuario.md` conserva la Feature **F4.2 Estaciones de referencia** (HU-4.2.1 *Registrar una estación como referencia, V-29*) y la **F4.4 Exportación de modelos** con HU-4.4.1 *Listar y consultar modelos, V-32* y HU-4.4.3 *Aplicar un modelo a una estación*. La especificación retiró V-29 y V-32 y establece que los modelos no se aplican a los datos ni se guardan (`RN-35`, `PA-53`, `PA-55`) | Retirar esas historias, o reescribirlas (la descarga del modelo está en V-30). Ya estaba en `consolidado_pendientes.md` como `DES-11` |
| 2 | **`consolidado_pendientes.md` desactualizado** | Se hizo sobre la especificación v5 y el documento fundacional v2. Preguntas como `Q-43` (estación recién creada), `Q-45` (*timeout* y reintentos) y parte de `Q-46` y `Q-49` ya tienen respuesta en la v6 | Revisarlo y marcar las respondidas |
| 3 | **Plantilla del tópico MQTT** | La especificación (V-27) usa `estaciones/{id_estacion}/lecturas` y el documento fundacional usa `idi-fr-05/v1/stations/{station_id}/readings` (`INC-08`) | Decidir una convención al cerrar el contrato (`PA-50`) |
| 4 | **Prioridad de las alertas** | La contextualización exige las alertas de integración en el criterio de éxito del objetivo 2 y las historias las ponen como *Should* (`INC-12`) | Separar alertas de integración (*Must*) de las de umbral (*Should*) |
| 5 | **Nombre de la plataforma** | `PA-01`: se sabe quién lo elige, pero el nombre no se ha definido | Definirlo antes de la demo del 4 de diciembre |

---

## 3. Criterio 3: puntos abiertos e Issues

**Estado de los 56 puntos abiertos:** 11 abiertos, 10 parciales (incluidos `PA-36` y `PA-46`, resueltos "en lo principal"), 1 aplazado (`PA-51`, LoRa) y 34 resueltos o descartados.

No puedo verificar desde el repositorio si ya existen Issues en Azure Boards. La tabla propone **un Issue por punto abierto** con responsable y fecha límite, para crearlo o contrastarlo con el tablero.

**Reglas usadas**
- **Fecha límite:** el viernes anterior al Sprint en que se construye la historia bloqueada (`cronograma_proyecto.md` §5). Los viernes son los días de Review: 20 y 27 de noviembre; 4, 11 y 18 de diciembre.
- **Quién decide:** quien tiene la información; las preguntas están numeradas (`Q-xx`) en `consolidado_pendientes.md`.
- **Quién gestiona el Issue:** el estudiante de la pista correspondiente (**A** = plataforma pública y administración, Estudiante 1; **B** = ingesta y calibración, Estudiante 2).
- **Si no hay respuesta:** se aplica una **propuesta por defecto** documentada y avalada por el director, y el punto queda marcado como pendiente de validación (regla de `documento_fundacional.md` §1.2).
- ★ = bloquea una historia *Must* del Sprint siguiente.

### 3.1 Antes del Sprint 09 (empieza el 23 de noviembre)

| PA | Tema | Historias bloqueadas | Decide | Gestiona | Fecha límite | Si no hay respuesta |
|----|------|----------------------|--------|:--------:|:------------:|---------------------|
| `PA-50` ★ | Estructura del JSON con mensaje de ejemplo, tópicos, QoS, códigos de error y qué hacer con los mensajes rechazados (`Q-31`) | HU-2.1.1, HU-2.2.2, HU-2.5.3 | Ingeniería Electrónica | B | **2026-11-20** | Avanzar con el contrato v0.1 y aislar los cambios en V-27 |
| `PA-09` ★ | Estructura concreta de la creación de estaciones (depende de `PA-50`) | HU-2.3.1, HU-2.5.1 | Director y Electrónica | A | **2026-11-20** | Mismos campos de V-14 con el formato base versionado |

### 3.2 Antes del Sprint 10 (30 de noviembre)

| PA | Tema | Historias bloqueadas | Decide | Gestiona | Fecha límite | Si no hay respuesta |
|----|------|----------------------|--------|:--------:|:------------:|---------------------|
| `PA-32` ★ | Matriz de códigos de error por sensor; el `-1` choca con temperaturas reales (`Q-34`) | HU-2.2.3, HU-2.6.1 | Electrónica | B | **2026-11-27** | Código de error explícito o valor nulo en el contrato (no usar `-1`) |
| `PA-31` ★ | Cálculo del estado de sensores: umbral crítico, variable con error, tiempo para *Offline*, ventana (`Q-44`) | HU-2.6.1 | Director, con el equipo | B | **2026-11-27** | Usar la última lectura (recomendación de la especificación) |
| `PA-25` ★ | Valores del intervalo de actualización y del tiempo máximo sin mensajes; si es único o por estación (`Q-51`) | HU-2.2.5, HU-3.1.4, HU-3.6.2 | Director | B | **2026-11-27** | Tiempo máximo de 10 minutos y valor por estación |
| `PA-24` ★ | Umbrales: globales por variable o por estación (`Q-25`) | HU-3.1.2, HU-3.6.1, HU-2.6.2 | Investigador principal y Ambiental | A | **2026-11-27** | Umbral por variable con sobrescritura por estación y valores por defecto basados en la normativa |
| `PA-56` ★ | Colores del mapa: última lectura o promedio, nivel más alto, color sin alertas, huecos, *Inactive* (`Q-26` a `Q-28`) | HU-3.1.2, HU-3.1.3 | Investigador principal y Ambiental | A | **2026-11-27** | Última lectura, nivel más alto entre variables y gris distinto para *Inactive* |

### 3.3 Antes del Sprint 11 (7 de diciembre)

| PA | Tema | Historias bloqueadas | Decide | Gestiona | Fecha límite | Si no hay respuesta |
|----|------|----------------------|--------|:--------:|:------------:|---------------------|
| `PA-46` ★ | Descargas: valores de los límites por IP, rango máximo de fechas y tamaño, identificación de la persona, servicio de *captcha* (`Q-49`) | HU-3.3.1, HU-3.3.3 | Director y equipo | A | **2026-12-04** | Identificador aleatorio en cookie, límites generosos por IP y *captcha* gratuito |
| `PA-52` ★ | Analítica: modelos mínimos, ElasticNet, V-31, valor p, conjunto de prueba (`Q-11`, `Q-12`, `Q-15`, `Q-16`) | HU-4.1.1, HU-4.3.1, HU-4.3.2 | Investigador principal | B | **2026-12-04** | Modelos mínimos RLM y ANN, división temporal 70/30 y R² de prueba |
| `PA-36` | Datos de estaciones ocultas: tablas, detalle del administrador, calibración, retorno al mostrar (`Q-46`) | HU-3.2.5, HU-3.3.1, HU-4.3.1 | Director | A | **2026-12-04** | Aplicar la regla a gráficos, tablas y descargas; vuelven al mostrar la estación (propuesto en `RN-39`) |
| `PA-01` | Nombre de la plataforma (`Q-42`) | HU-3.4.1 | Equipo | A | **2026-12-04** | Nombre provisional y título genérico |

### 3.4 Antes del Sprint 12 (14 de diciembre)

| PA | Tema | Historias bloqueadas | Decide | Gestiona | Fecha límite | Si no hay respuesta |
|----|------|----------------------|--------|:--------:|:------------:|---------------------|
| `PA-48` ★ | Administradores: primer administrador, ingreso con Microsoft, vigencia del enlace de activación, datos editables, eliminación sin restricciones (`Q-48`) | HU-3.4.1, HU-3.5.1 | Director | A | **2026-12-11** | Primer administrador por comando de despliegue; enlace de 24 h; editar solo nombre y correo; sin ingreso con Microsoft |
| `PA-45` ★ | Servicio de geocodificación (`Q-52`, `SPK-07`) | HU-2.3.2 | Equipo | A | **2026-12-11** | OpenStreetMap con Nominatim |
| `PA-54` | Formato de exportación de los modelos que no son redes neuronales y metadatos (`Q-13`, `Q-14`) | HU-4.4.2 | Investigador principal | B | **2026-12-11** | RLM en JSON, ANN en `.keras`, el resto con `joblib` |
| `PA-29` | Valores de la recuperación de contraseña: 60 s entre reenvíos, 5 por hora, 60 minutos de vigencia (`Q-51`) | HU-3.4.3, HU-3.4.4 | Director | A | **2026-12-11** | Valores propuestos en V-10 |
| `PA-43` | Pie de página: titular de derechos, correo de contacto, teléfono, dirección y quién redacta los textos legales (`Q-24`) | HU-3.2.7 y el pie de todas las vistas | Investigador principal y área legal | A | **2026-12-11** (antes de producción, 18-dic) | Texto provisional y correo del proyecto |

### 3.5 Antes del Sprint 13 (21 de diciembre)

| PA | Tema | Historias bloqueadas | Decide | Gestiona | Fecha límite | Si no hay respuesta |
|----|------|----------------------|--------|:--------:|:------------:|---------------------|
| `PA-33` | Criterios numéricos de anomalía (`Q-29`) | HU-2.6.3 | Ambiental | B | **2026-12-18** | Rangos físicos del catálogo y variación máxima entre lecturas a definir con simulador |
| `PA-34` | Frecuencia de alertas por umbral y anomalía (`Q-30`) | HU-2.6.2 | Director | B | **2026-12-18** | Una alerta por episodio |
| `PA-47` | Evidencia de las alertas y su retención (`Q-50`) | HU-2.6.4, HU-2.6.5 | Director | B | **2026-12-18** | Evidencia como foto fija; retención de 12 meses |
| `PA-37` | Transición *Inactive* → *Hidden* y etiqueta del botón (`Q-47`) | HU-2.3.4 | Director | A | **2026-12-18** | Permitir ocultar una *Inactive*; etiqueta *Habilitar* |

### 3.6 Sin bloqueo de historias *Must* (vistas *Could*)

| PA | Tema | Historias | Decide | Gestiona | Fecha límite | Si no hay respuesta |
|----|------|-----------|--------|:--------:|:------------:|---------------------|
| `PA-28` | Restaurar estaciones eliminadas (`Q-47`) | HU-2.7.1 | Director | A | **2026-12-18** | No restaurar |
| `PA-44` | Acceso a la vista de estaciones eliminadas (`Q-53`) | HU-2.7.1 | Director | A | **2026-12-18** | Botón en el listado (V-03) para administradores |
| `PA-40` | Eliminación de cuentas: pérdida de trazabilidad y último administrador (`Q-48`) | HU-3.5.3 | Director | A | **2026-12-18** | Impedir eliminar al último administrador; conservar el ID |

**Aplazado:** `PA-51` (LoRa) queda para fases futuras. **Con detalles por confirmar pese a estar resueltos:** `PA-01` y `PA-29` (incluidos arriba).

### 3.7 Lo que hay que hacer en Azure Boards

1. Crear (o verificar) **un Issue por fila** de las tablas 3.1 a 3.5 con tipo *Issue*, responsable, *Due Date* y la propuesta por defecto en la descripción.
2. Enlazar cada Issue con las historias que bloquea mediante *Predecessor/Successor* (`contexto_azure_devops.md` §8.1).
3. Las filas de 3.6 pueden crearse sin bloquear, con su fecha.
4. Electrónica no tiene acceso a Azure DevOps (`documento_fundacional.md` §1.1): los Issues `PA-50` y `PA-32` deben llegarle por correo o reunión (`Q-36`).

---

## 4. Criterio 2: control de cambios de la especificación

### 4.1 Lo que ya cumple

| Versión de la especificación | Conjunto de cambios | Registro |
|------------------------------|---------------------|----------|
| 3 → 4 | Reunión del 28 de septiembre | `GC-001` |
| 4 → 5 | Alineación con la contextualización | `GC-008` |
| 5 → 6 | Cambios, correcciones y respuestas a puntos abiertos | `GC-009` |

La cadena es **continua**. Los registros `GC-002` a `GC-007` modifican la contextualización o los documentos de Azure y del plan y indican que la especificación no cambia; la sección 8 de la especificación declara que, desde la versión 4, el control se lleva en `gestion_cambios.md`. El último registro es **`GC-009`** (2026-10-27); el siguiente es **`GC-010`**.

### 4.2 Lo que falta registrar

Desde `GC-009` no se ha modificado la especificación, pero **hay decisiones posteriores que la tocan o tocan documentos controlados**. Si el PO las aprueba, deben quedar en un `GC-010`:

| # | Cambio propuesto | Documento controlado | Origen |
|--:|------------------|----------------------|--------|
| 1 | Agregar la línea *Objetivo* a las 12 ventanas y los *Estados* a las 5 vistas de la sección 5 | Especificación (v6 → v7) | Esta validación |
| 2 | Reemplazar la restricción `R-10` ("bróker administrado") por "bróker propio" | Contextualización (v11 → v12) | `ADR-0007` |
| 3 | Reflejar la reutilización de la interfaz Next.js (sin cambio de requisitos) | Ninguno; queda en el `ADR-0005` | `ADR-0005` |
| 4 | Replanificación: fecha de entrega al 2027-01-08 (resuelve la parte de fechas de `PC-12` y `INC-11`) | Contextualización (`R-03`, `PC-12`) | `cronograma_proyecto.md` |
| 5 | Retirar las historias de V-29 y V-32 y revisar F4.2 y F4.4 | `historias_usuario.md` (no es documento controlado hoy) | Sección 2.3 |

> Los cambios 2, 4 y 5 afectan documentos que **no se han modificado**. No los apliqué: es una decisión del PO y de los estudiantes.

### 4.3 Borrador del registro `GC-010` (para pegar en `gestion_cambios.md`)

```markdown
## GC-010 — 2026-11-18 — Validación de la especificación y decisiones de arquitectura

**Origen:** validación de la especificación (HU-1.2.1) y ADR de arquitectura (HU-1.2.3).
**Versiones:** plataforma_web_descripcion.md 6 → 7 (si el PO aprueba los cambios de forma);
contextualizacion.md 11 → 12 (si el PO aprueba el cambio de R-10 y de las fechas).

### Decisiones
| # | Decisión |
|---|----------|
| D-61 | (Pendiente de aprobación del PO) Bróker MQTT propio (Mosquitto) en lugar de administrado, ADR-0007. |
| D-62 | (Pendiente de aprobación del PO) Fecha de entrega 2027-01-08 y cronograma de replanificación. |

### Cambios en plataforma_web_descripcion.md (versión 6 → 7)
| # | Sección | Tipo | Cambio | Motivo |
|---|---------|------|--------|--------|
| 1 | V-05, V-06, V-07, V-08, V-12, V-14, V-19, V-21, V-26, V-28, V-34, V-35 | Agregado | Línea Objetivo | Validación HU-1.2.1 |
| 2 | V-06, V-07, V-11, V-14, V-17 | Agregado | Estados de la vista | Validación HU-1.2.1 |

### Cambios en contextualizacion.md (versión 11 → 12)
| # | Sección | Tipo | Cambio | Motivo |
|---|---------|------|--------|--------|
| 1 | 3.4 R-10 | Modificado | Bróker MQTT propio | D-61 |
| 2 | 3.4 R-03 y 9 PC-12 | Modificado | Fecha de entrega 2027-01-08 | D-62 |
```

---

## 5. Propuesta de texto para cerrar las brechas de la sección 2.1

**Marcado *(propuesto)***: el texto sale de lo que ya dice cada vista y de las reglas de negocio; el PO debe validarlo.

### 5.1 Líneas *Objetivo* que faltan

| Vista | Objetivo propuesto |
|-------|--------------------|
| V-05 | Permitir que cualquier persona genere y descargue archivos CSV o JSON con las series de datos de las estaciones visibles, sin registrarse. |
| V-06 | Modificar el nombre, la ubicación y la descripción de una estación. |
| V-07 | Cambiar la disponibilidad de una estación (deshabilitar, habilitar o mostrar) con confirmación del administrador. |
| V-08 | Eliminar una estación de forma lógica, tras confirmar con un motivo y la contraseña del administrador (`RN-13`). |
| V-12 | Actualizar los datos editables del perfil del administrador. |
| V-14 | Registrar una estación nueva con sus sensores y su formato de mensaje, y entregar una sola vez sus credenciales de conexión (`RN-28`). |
| V-19 | Eliminar la propia cuenta del administrador, con desactivación y anonimización irreversibles (`RN-20`). |
| V-21 | Cambiar la contraseña con la sesión iniciada. |
| V-26 | Asignar y retirar sensores del catálogo en una estación (`RN-01`). |
| V-28 | Regenerar las credenciales de conexión de una estación con el bróker, invalidando las anteriores (`RN-28`). |
| V-34 | Editar el nombre y el correo de otro administrador y reenviar su enlace de activación (propuesto, `PA-48`). |
| V-35 | Eliminar la cuenta de otro administrador con la misma anonimización de V-19 (`RN-20`). |

### 5.2 Estados que faltan

| Vista | Estados propuestos |
|-------|--------------------|
| V-06 | Carga de los datos actuales; campos con error (nombre vacío, ubicación inválida o fuera de la zona esperada); error al guardar; conflicto por edición simultánea. |
| V-07 | Confirmación pendiente; procesando; error al sincronizar con el bróker al dejar o volver a escuchar la estación (`RN-38`). |
| V-11 | Carga del perfil; error al cargar. |
| V-14 | Carga del catálogo de sensores y de los formatos; campos con error (nombre, ubicación, al menos un sensor, formato obligatorio, `RF-136`); error al crear o al sincronizar con el bróker; credenciales mostradas una sola vez (`C-12`). |
| V-17 | Carga; alerta no encontrada; estación eliminada (enlace a V-18); evidencia sin registros. |

---

## 6. Constancia de la validación del PO

**Estado: pendiente.** La especificación no se considera validada hasta que el PO la revise y quede registrada su decisión en el acta del Release. Escenario de validación de la Feature F1.2: *"El PO revisa la especificación funcional y confirma que las vistas y requisitos reflejan lo acordado"*.

| Campo | Contenido |
|-------|-----------|
| Documento | `plataforma_web_descripcion.md`, versión 6 (o 7 si se aprueba `GC-010`) |
| Decisión del PO | Validada / Validada con observaciones / No validada |
| Observaciones | |
| Cambios aprobados | `GC-xxx` |
| Acta | `Actas/Release-NN` |
| Fecha | |

---

## 7. Siguientes pasos

1. El PO responde las preguntas de la sección 3 (ordenadas por fecha) y revisa la especificación.
2. Los estudiantes crean o verifican los Issues de la sección 3.7.
3. Si el PO aprueba, aplicar la sección 5, registrar `GC-010` (sección 4.3) y subir la versión de la especificación.
4. Corregir `historias_usuario.md` (sección 2.3, hallazgo 1) y revisar `consolidado_pendientes.md`.
5. Registrar la validación en el acta del Release (sección 6).
