# Modelo de datos

**Proyecto:** Plataforma web de monitoreo de calidad del aire (IDI-FR-05).
**Documento:** DOC-09. **Historia:** HU-1.2.3.
**Versión:** 1 (propuesta, pendiente de aceptación del PO).
**Fecha:** 2026-11-18.
**Base de datos:** PostgreSQL con TimescaleDB, autoalojado ([`ADR-0006`](../../adr/0006-postgresql-timescaledb.md)).
**Fuentes:** `plataforma_web_descripcion.md` v6 (estados §2, reglas `RN-xx`, requisitos `RNF-xx`), `contextualizacion.md` §7.2 (volumen) y `riesgos_por_requisito.md` (riesgos `RQ-xx` que condicionan el diseño).

> **Estado.** Es un diseño sobre papel: **no hay migraciones ni se ha probado con datos**. `SPK-03` debe medir tamaño y rendimiento con el volumen del proyecto. Los nombres de tablas y columnas están en español, sin tildes, para coincidir con el lenguaje del proyecto; si el equipo prefiere inglés, se cambia en un solo ADR.

---

## 1. Principios de diseño

| # | Principio | Origen |
|--:|-----------|--------|
| 1 | Las lecturas se guardan en **formato largo**: una fila por valor (estación, sensor, variable, instante). Agregar sensores o variables no cambia el esquema | `S-04`, `RQ-82`, `ADR-0006` |
| 2 | Todas las fechas se guardan en **UTC** (`timestamptz`) y se muestran en `America/Bogota` | `R-09`, `RNF-05` |
| 3 | Los **datos originales nunca se reemplazan**; la calibración no escribe en la base | `RN-32`, `RN-35` |
| 4 | **Un solo filtro por estado y rol** en la capa de consultas para ocultar lo *Hidden* y *Deleted* | `RN-39`, `RQ-15`, `RQ-23`, `RQ-36` |
| 5 | La eliminación de estaciones y cuentas es **lógica**; las cuentas se anonimizan conservando el ID | `RN-04`, `RN-20` |
| 6 | Contraseñas, tokens y credenciales se guardan **solo como *hash*** | `RNF-07` |
| 7 | El estado y el nivel de alerta de cada estación se **precalculan** y se guardan | `RQ-13`, `RQ-17`, `RQ-146` |
| 8 | Los agregados para los gráficos largos los mantiene la base de datos (agregados continuos) | `RNF-04`, `RQ-18` |

---

## 2. Diagrama entidad-relación

```mermaid
erDiagram
    ADMINISTRADOR ||--o{ SESION : abre
    ADMINISTRADOR ||--o{ TOKEN_CUENTA : recibe
    ADMINISTRADOR ||--o{ ALERTA_VISTA : marca
    ALERTA ||--o{ ALERTA_VISTA : "vista por"
    ADMINISTRADOR ||--o{ ALERTA : "origina (informativa)"

    SENSOR_CATALOGO ||--o{ SENSOR_VARIABLE : mide
    VARIABLE ||--o{ SENSOR_VARIABLE : "es medida por"
    SENSOR_CATALOGO ||--o{ ESTACION_SENSOR : "se instala en"
    ESTACION ||--o{ ESTACION_SENSOR : tiene

    FORMATO_MENSAJE ||--o{ FORMATO_VERSION : versiona
    FORMATO_MENSAJE ||--o{ ESTACION : "interpreta mensajes de"
    ESTACION ||--|| CREDENCIAL_ESTACION : "se conecta con"

    ESTACION ||--o{ LECTURA : produce
    SENSOR_CATALOGO ||--o{ LECTURA : origina
    VARIABLE ||--o{ LECTURA : "es de"

    VARIABLE ||--o{ UMBRAL : "tiene"
    ESTACION ||--o{ UMBRAL : "sobrescribe (opcional)"

    ESTACION ||--o{ ALERTA : "genera (si aplica)"
    ESTACION ||--o{ MENSAJE_RECHAZADO : "recibe rechazados"

    ADMINISTRADOR {
        uuid id PK
        text nombre
        text correo UK
        text hash_contrasena
        text hash_contrasena_anterior
        enum estado "New, Active, Deleted"
        timestamptz creado_en
        timestamptz activado_en
        timestamptz eliminado_en
        uuid eliminado_por FK
    }
    ESTACION {
        int id PK
        text codigo UK "usado en el topico MQTT"
        text nombre
        text descripcion
        numeric latitud
        numeric longitud
        enum estado "NoData, Active, Warning, Error, Inactive, Hidden, Deleted"
        enum nivel_alerta "Ninguno, Warning, Critical"
        int formato_id FK
        timestamptz primer_mensaje_en
        timestamptz ultimo_mensaje_en "hora de llegada al servidor"
        timestamptz eliminada_en
        text motivo_eliminacion
        uuid eliminada_por FK
        int version
    }
    LECTURA {
        timestamptz tiempo PK
        int estacion_id PK
        smallint sensor_id PK
        smallint variable_id PK
        float8 valor
        smallint codigo_error "segun PA-32"
        bool corregida "marca de tiempo corregida"
    }
```

El diagrama muestra las entidades principales y los campos clave; el diccionario completo está en la sección 3.

---

## 3. Diccionario de datos

### 3.1 Cuentas y sesiones (V-01, V-10, V-13, V-33 a V-36)

| Tabla | Columnas principales | Reglas y notas |
|-------|----------------------|----------------|
| `administrador` | `id uuid PK`, `nombre`, `correo` (único, **normalizado** en minúsculas y sin espacios, `RQ-57`), `hash_contrasena`, `hash_contrasena_anterior` (para `RN-07`), `estado` (`New`, `Active`, `Deleted`), `creado_en`, `activado_en`, `eliminado_en`, `eliminado_por` | Un solo rol (`admin`, `RN-11`). Estado según §2.1 de la especificación. Al eliminar, `nombre` y `correo` se reemplazan por valores ficticios con UUID (`RN-20`, `RQ-53`) y se conserva `id`. El primer administrador se crea con un comando de despliegue (`RQ-125`) |
| `sesion` | `id` (SHA-256 del token; **el token solo vive en la cookie**), `administrador_id FK`, `creada_en`, `vence_en`, `ultima_actividad_en`, `revocada_en` | Sesión **en el servidor** para poder invalidarla al cerrar sesión, cambiar la contraseña o eliminar la cuenta (`RQ-07`, `RQ-48`, `RQ-140`). Se entrega en una cookie `HttpOnly` |
| `token_recuperacion` (enlaces de cuenta) | `id`, `administrador_id FK`, `tipo` (`activacion`, `recuperacion`), `token_hash`, `creado_en`, `vence_en`, `usado_en`, `invalidado_en` | Un solo uso y con vencimiento; solo se guarda el *hash* (`RNF-07`, `RQ-49`, `RQ-141`). Activación: 24 h (propuesto). Conserva el nombre de la primera versión; `tipo` se añadió en la migración 0009 |

### 3.2 Catálogo de sensores y variables (V-25, V-26)

| Tabla | Columnas principales | Reglas y notas |
|-------|----------------------|----------------|
| `variable` | `id smallint PK`, `clave` (único; identificador del contrato MQTT, por ejemplo `pm25`), `nombre`, `simbolo`, `unidad`, `minimo_fisico`, `maximo_fisico`, `valor_centinela` | Precargada con las 11 variables de §2.3 de la especificación. Los rangos físicos y el valor centinela **están sin definir (NULL)** mientras no se validen (`PA-32`, `PC-09`); con ellos vacíos la ingesta no descarta valores fuera de rango. Alimentan las anomalías (`RQ-70`). No se puede cambiar la unidad si ya hay lecturas (`RQ-81`) |
| `sensor_catalogo` | `id smallint PK`, `clave` (único; identificador del contrato, por ejemplo `honeywell`), `nombre_corto`, `fabricante`, `modelo`, `hoja_tecnica_url`, `activo` | Precargada con Winsen, Honeywell y AM2305B. No se elimina un sensor con datos: se desactiva (`RQ-83`) |
| `sensor_variable` | `sensor_id FK`, `variable_id FK` (PK compuesta), `minimo_fisico`, `maximo_fisico` | Matriz de §2.3: qué variables mide cada sensor. El **rango físico es por sensor** (V-25): un mismo `temperature` puede tener un rango en un sensor y otro en otro; si es NULL se usa el de `variable`. La ingesta busca primero el del sensor |
| `estacion_sensor` | `estacion_id FK`, `sensor_id FK` (PK compuesta), `estado` (`Ok`, `Warning`, `Offline`), `ultimo_dato_en`, `asignado_en`, `retirado_en` | Sensores instalados en cada estación (`RN-01`) y su estado (`RN-16`). El retiro conserva la fila (con `retirado_en`) para no perder el contexto de las lecturas |

### 3.3 Estaciones, formatos y credenciales (V-06 a V-08, V-14, V-18, V-27, V-28)

| Tabla | Columnas principales | Reglas y notas |
|-------|----------------------|----------------|
| `estacion` | `id int PK`, `codigo` (único; entra en el tópico MQTT), `nombre`, `descripcion`, `direccion`, `latitud`, `longitud`, `estado` (`NoData`, `Active`, `Warning`, `Error`, `Inactive`, `Hidden`, `Deleted`), `nivel_alerta` (`Ninguno`, `Warning`, `Critical`), `formato_id` (sin FK; NULL = formato base), `primer_mensaje_en`, `ultimo_mensaje_en`, `creada_en`, `creada_por`, `eliminada_en`, `eliminada_por`, `motivo_eliminacion`, `version` | `estado` según `RN-15` y las transiciones de §2.2. `nivel_alerta` es el color del mapa (`RN-37`) y se **recalcula al llegar cada lectura** (`RQ-146`). `ultimo_mensaje_en` se mide con la hora de llegada al servidor (`RN-34`). `version` sirve para control de versión optimista en la edición (`RQ-37`). Una estación nueva o recién habilitada queda en `NoData` (`RN-15`). Se valida que las coordenadas estén en la zona esperada (`RQ-39`) |
| `credencial_estacion` | `estacion_id PK/FK`, `usuario_broker` (único), `creada_en`, `regenerada_en`, `revocada_en`, `sincronizada_con_broker` (false mientras no exista la integración real con el bróker, F2.5) | **La contraseña no se guarda en esta base:** el bróker guarda su propio *hash* y la plataforma muestra la contraseña una sola vez (`RN-28`, `RQ-61`, `RQ-93`). Esta tabla solo registra el usuario del bróker y las fechas de rotación |
| `formato_mensaje` | `id int PK`, `nombre` (único), `descripcion`, `creado_en`, `creado_por` | Un formato puede compartirse entre varias estaciones (las 5 de la primera fase, `RQ-88`) |
| `formato_version` | `id`, `formato_id FK`, `numero` (único con el formato), `definicion jsonb`, `vigente_desde`, `creado_por`, `activa` | Cada guardado crea una versión nueva y deja vigente solo esa; **las anteriores no se editan** (`RF-264`). `definicion` dice dónde está cada dato dentro del JSON: ruta de la estación (opcional), de la marca de tiempo (con su patrón) y de cada variable por sensor, y de los códigos de error. Las rutas usan una sintaxis acotada (`a.b[0].c`, sin comodines ni evaluación, `RQ-130`). **No hay plantilla de tópico por formato todavía** (ver `contrato_mqtt.md` §2) |

### 3.4 Lecturas (hypertable)

| Tabla | Columnas | Reglas y notas |
|-------|----------|----------------|
| `lectura` | `tiempo timestamptz` (instante efectivo), `estacion_id int`, `sensor_id smallint`, `variable_id smallint`, `valor float8`, `codigo_error smallint NULL`, `corregida boolean` | **Hypertable** particionada por `tiempo` en trozos de 7 días. Clave única `(estacion_id, sensor_id, variable_id, tiempo)`: evita duplicados por reenvíos de QoS 1. Si la marca de tiempo de la estación no es válida, `tiempo` es la hora de recepción y `corregida = true` (`RN-33`). `valor` y `codigo_error` dependen de la matriz de códigos de error (`PA-32`): hasta definirla, un código de error se guarda con `valor` nulo y el código en `codigo_error`, y no como `-1` (`RQ-71`). **No se guardan** datos de estaciones sin escucha (`RN-38`) |
| `recepcion` | `recibido_en timestamptz`, `estacion_id int` (PK compuesta), `corregida boolean`, `valida boolean` | **Una fila por mensaje recibido** (no por valor): es la base de los **huecos "sin datos"** y de la **desconexión**, que se miden con la **hora de llegada** al servidor y no con la marca de tiempo de la estación (`RN-34`); `lectura.tiempo` puede ser la marca de la estación (a veces corregida) y no sirve para eso. `valida = false` para los mensajes rechazados, que no cuentan como datos en los huecos. Hypertable con trozos de 30 días. A 24 meses y 5 estaciones son ≈ 10,5 millones de filas (≈ 0,4 GB con 40 bytes por fila, *supuesto*), unas 16 veces menos que las lecturas |

### 3.5 Umbrales y configuración (V-15)

| Tabla | Columnas principales | Reglas y notas |
|-------|----------------------|----------------|
| `umbral` | `id`, `variable_id FK`, `estacion_id FK NULL`, `advertencia`, `critico`, `actualizado_en`, `actualizado_por` | Umbral **por variable**, con sobrescritura opcional por estación (`RQ-64`). Valores por defecto de la propuesta basada en la Resolución 2254 de 2017 (`PA-24`, `RN-37`). Restricción: `advertencia < critico` |
| `configuracion` | `clave PK`, `valor`, `actualizado_en`, `actualizado_por`, `version` | Intervalo de actualización, tiempo máximo sin mensajes (10 minutos por defecto, `PA-25`) y demás parámetros (`RF-140` a `RF-144`). Se conserva la versión anterior (`RQ-67`) |

### 3.6 Alertas (V-16, V-17)

| Tabla | Columnas principales | Reglas y notas |
|-------|----------------------|----------------|
| `alerta` | `id`, `tipo` (de la tabla de §2.6), `estado` (`Warning`, `Critical`, `Informative`), `estacion_id NULL`, `sensor_id NULL`, `variable_id NULL`, `administrador_id NULL`, `abierta_en`, `cerrada_en NULL`, `descripcion`, `evidencia jsonb`, `creada_en` | **Una alerta por episodio:** se abre al cruzar el umbral y se cierra al normalizarse (`RQ-68`, `PA-34`). `evidencia` guarda una **foto fija** de los registros al generar la alerta, para que no cambie después (`RQ-76`). `administrador_id` solo en las informativas por acción (`RN-26`). Se conserva aunque se elimine la estación (V-18, `RQ-77`) |
| `alerta_vista` | `alerta_id FK`, `administrador_id FK`, `vista_en` (PK compuesta) | Marca de vista **individual** (`RN-09`). Solo existe una fila por alerta vista; la ausencia significa "sin ver" (`RQ-73`). El contador de la barra lateral cuenta las alertas sin fila para el administrador (`RQ-02`) |
| `mensaje_rechazado` | `id`, `estacion_id NULL`, `recibido_en`, `motivo`, `fragmento` (truncado), `topico` | Para diagnosticar fallas de formato (`RQ-90`, `RN-29`). Retención corta y tamaño limitado (sección 7) |

### 3.7 Archivos de descarga (V-05)

| Tabla | Columnas principales | Reglas y notas |
|-------|----------------------|----------------|
| `solicitud_archivo` | `id` (aleatorio largo), `cliente_id` (cookie aleatoria), `ip`, `estado` (`Validating`, `Generating`, `Generated`, `Error`, `Canceled`), `filtros jsonb`, `progreso`, `formato` (`csv`, `json`), `ruta`, `tamano_bytes`, `creada_en`, `vence_en` | Identifica a la persona por un identificador de cliente y no solo por IP (`RQ-34`, `RQ-118`). **No es un historial:** la fila y el archivo se eliminan a las 12 horas o cuando la persona genera otro (`RN-40`). `ruta` apunta a un volumen aparte de la base de datos (`RQ-35`) |

### 3.8 Lo que **no** se guarda

- **Calibraciones, modelos y resultados** (`RN-35`, `PCAL-13`): el módulo entrena en memoria y el administrador descarga el modelo. No hay tablas del módulo de calibración.
- **Datos calibrados o estimados** (`RN-32`).
- **Contraseñas o tokens en claro** (`RNF-07`).
- **Historial de archivos generados** (`RN-40`).
- **Datos de estaciones sin escucha** durante el periodo en que lo están (`RN-38`).

---

## 4. Vistas y reglas de visibilidad

| Vista o función | Qué resuelve |
|-----------------|--------------|
| `estacion_visible_publica` | Estaciones en `NoData`, `Active`, `Warning`, `Error` o `Inactive` (no `Hidden` ni `Deleted`) para el mapa y el listado de visitantes (`RN-03`, `RN-04`) |
| `estacion_visible_admin` | Todas menos `Deleted` para el listado del administrador (`Hidden` incluida) |
| `lectura_visible` | Lecturas unidas a estaciones **no** `Hidden` ni `Deleted`, para gráficos, tablas y exportaciones de **cualquier rol** (`RN-39`) |

Todas las consultas de gráficos, tablas y exportación pasan por `lectura_visible`: es el **filtro único** que evita que se filtre un dato oculto (`RQ-15`, `RQ-23`, `RQ-36`, `RQ-121`). La regla de si el módulo de calibración puede usar esas lecturas está abierta (`PA-36`); si se aprueba, la calibración usaría una consulta aparte y auditada.

---

## 5. Índices y restricciones

| Tabla | Índice o restricción | Para qué |
|-------|----------------------|----------|
| `lectura` | `UNIQUE (estacion_id, sensor_id, variable_id, tiempo)` | Evitar duplicados; consulta por serie |
| `lectura` | `(estacion_id, variable_id, tiempo DESC)` | Últimos registros y gráficos de una estación (`RQ-28`) |
| `estacion` | `UNIQUE (codigo)`; `(estado)` | Resolver el tópico; filtrar por estado |
| `administrador` | `UNIQUE (correo)` normalizado | Evitar cuentas duplicadas (`RQ-57`) |
| `alerta` | `(estado, abierta_en DESC)`; `(estacion_id, abierta_en DESC)` | Lista paginada y filtros de V-16 (`RQ-72`) |
| `alerta_vista` | PK `(alerta_id, administrador_id)` | Contador de alertas sin ver (`RQ-02`) |
| `sesion`, `token_cuenta` | `(vence_en)` | Limpieza de vencidos |
| `solicitud_archivo` | `(cliente_id)`, `(vence_en)` | Un solo archivo por persona y limpieza (`RN-40`) |
| `umbral` | `CHECK (advertencia < critico)`; índice `(variable_id, estacion_id)` | Un umbral por variable y estación. La unicidad **la garantiza el servicio** (actualiza si existe): una restricción `UNIQUE` no sirve para el global porque `estacion_id` es NULL y SQL no compara NULL con NULL |

---

## 6. Volumen, agregación y retención

### 6.1 Volumen (≈ 168 millones de valores en 24 meses)

| Dato | Valor | Cálculo |
|------|------:|---------|
| Valores por día (5 estaciones) | 230.400 | 5 × 2.880 mensajes × 16 valores |
| Valores en 24 meses | **168.192.000** | 230.400 × 730 |
| Sin comprimir | ≈ 16,8 GB | 100 bytes por valor *(supuesto)* |
| Comprimido (conservador, 5×) | ≈ 3,4 GB | *(supuesto; medir en `SPK-03`)* |

Variaciones por estaciones, sensores e intervalo: `plan_gestion_recursos_costos.md` §7. Aun con 20 estaciones (≈ 673 millones de valores) el volumen sin comprimir cabe en el volumen de bloque del plan gratuito (≈ 67 GB frente a hasta 200 GB, por verificar).

### 6.2 Estrategia de agregación

El objetivo es que **ningún gráfico necesite más de ≈ 1.500 puntos por serie**, para cumplir `RNF-04` y permitir un gráfico SVG sin lentitud.

| Rango del gráfico (`§2.7`) | Resolución | Origen de los datos | Puntos por serie |
|----------------------------|-----------|---------------------|-----------------:|
| Últimas 24 horas | Promedio por minuto | Se calcula sobre `lectura` con `time_bucket` (consulta acotada) | 1.440 |
| Última semana | Promedio por hora | Agregado continuo `lectura_hora` | 168 |
| Último mes | Promedio por hora | Agregado continuo `lectura_hora` | 720 |
| Último año | Promedio por día | Agregado continuo `lectura_dia` | 365 |
| Últimos 2 años | Promedio por día | Agregado continuo `lectura_dia` | 730 |

**Agregados continuos de TimescaleDB**

| Agregado | Contenido | Filas a 24 meses (5 estaciones) | Tamaño estimado |
|----------|-----------|--------------------------------:|----------------:|
| `lectura_hora` | `time_bucket('1 hour')` por estación, sensor y variable: promedio, mínimo, máximo y número de lecturas | 1.401.600 (16 × 24 × 730 × 5) | ≈ 0,14 GB *(supuesto de 100 bytes por fila)* |
| `lectura_dia` | `time_bucket('1 day')`, mismas medidas, calculado sobre `lectura_hora` | 58.400 (16 × 730 × 5) | ≈ 6 MB |

- **Promedios por minuto para la calibración:** no se materializan (serían ≈ 84 millones de filas, la mitad de las lecturas, sin ahorro real). Se calculan **al consultar**, solo para las estaciones y el periodo que el administrador selecciona (`RN-36`). El desfase de reloj entre estaciones se debe medir antes (`RQ-103`, `RQ-144`).
- **Huecos "sin datos":** se detectan por la diferencia entre las horas de llegada de mensajes consecutivos (más de 60 s, `RN-34`) y se muestran sin interpolar. En los agregados, un hueco se refleja en el número de lecturas (`n`) del intervalo.
- **Exportación (V-05):** consulta las lecturas **crudas** de `lectura_visible`, con rango máximo de fechas y tamaño máximo (valores por definir, `PA-46`) y generación por *streaming* (`RQ-30`).

### 6.3 Compresión y retención

| Objeto | Política | Valor propuesto | Razón |
|--------|----------|-----------------|-------|
| `lectura` | Compresión de trozos antiguos | A los **7 días**; `segmentby` estación, sensor y variable; `orderby` `tiempo DESC` | Reduce el volumen unas 5 veces *(supuesto)* y deja los datos recientes sin comprimir para escribir rápido |
| `lectura` | Retención de datos crudos | **24 meses completos** (el periodo de operación). **No se borra nada** mientras el volumen esté bajo el umbral | 3,4 GB comprimidos son una fracción de los 200 GB disponibles; borrar crudos no ahorra nada y se pierden datos de investigación |
| `lectura` | Disparador de limpieza | Si el uso del volumen supera el **60 %** o se agregan estaciones o sensores y la proyección supera el almacenamiento (`RG-02`) | Aplicar una política de retención que conserve los agregados |
| `lectura_hora` y `lectura_dia` | Retención | Se conservan **toda la vida de la plataforma** | Ocupan menos del 5 % del volumen crudo |
| `mensaje_rechazado` | Retención corta y límite de tamaño | **7 días** y máximo **10.000 filas**, fragmento truncado *(propuestos)* | Diagnóstico sin acumular (`RQ-90`) |
| `alerta` | Retención | **12 meses** para las cerradas *(propuesto, `PA-47`)*; las abiertas no se borran | Evita que la lista crezca sin límite (`RQ-72`) |
| `sesion` y `token_cuenta` | Limpieza de vencidos | Diaria | Seguridad y tamaño |
| `solicitud_archivo` y archivos | Eliminación | **12 horas** o al generar otro archivo (`RN-40`) | Regla de negocio |
| Estaciones y cuentas eliminadas | Se conservan con eliminación lógica | Cuentas anonimizadas (`RN-20`) | Trazabilidad |

> Si el PO acepta guardar los crudos 24 meses, esta es la estrategia. Si más adelante se agregan estaciones o sensores, la sección 6 de `plan_gestion_recursos_costos.md` calcula cuándo habría que activar el disparador.

### 6.4 Respaldos

- **Qué:** volcado lógico (`pg_dump`) diario de las tablas relacionales y de los agregados; para `lectura`, copia de los trozos ya comprimidos. *El método exacto se decide en `SPK-01`.*
- **Dónde:** fuera de la VM principal; en el *Object Storage* de Oracle y, si es posible, en otro proveedor con capa gratuita (`RG-15`).
- **Prueba:** restauración completa probada **antes de producción** (`OE3`, `HT-06r`) y después de forma periódica (`RG-05`).

---

## 7. Cómo evoluciona el modelo

| Cambio | Qué se toca | Qué **no** se toca |
|--------|------------|--------------------|
| Agregar un sensor o una variable | Filas en `sensor_catalogo`, `variable`, `sensor_variable` | La estructura de `lectura` |
| Agregar una estación | Fila en `estacion`, `estacion_sensor`, `credencial_estacion` | El esquema |
| Cambiar el formato del mensaje | Nueva fila en `formato_version` | `lectura` y los agregados |
| Cambiar el intervalo de envío | Solo el volumen | El esquema (el costo está en el plan de costos) |
| LoRa (fases futuras, `RN-30`) | La lectura se asocia a la estación de origen; probablemente una columna de estación de enlace en `estacion` | `lectura` |

Los cambios de esquema se hacen con **migraciones versionadas** (Alembic, `ADR-0004`). Si cambia la unidad de una variable que ya tiene datos, se crea una variable nueva (`RQ-81`).

---

## 8. Riesgos de datos y cómo los cubre este diseño

| Riesgo | Cobertura en el modelo |
|--------|------------------------|
| `RQ-18` Gráficos de 2 años sin agregación | Agregados continuos y regla de ≈ 1.500 puntos por serie |
| `RQ-15`, `RQ-23`, `RQ-36` Datos de estaciones ocultas | Filtro único en `lectura_visible` |
| `RQ-146` Carga al calcular el nivel de alerta del mapa | `estacion.nivel_alerta` precalculado |
| `RQ-35` Disco lleno por archivos | Volumen aparte, vencimiento de 12 h y cuota |
| `RQ-52` Anonimización incompleta | Datos personales solo en `administrador`; `alerta` guarda `administrador_id`, no el nombre |
| `RQ-76` Evidencia que cambia | `alerta.evidencia` como foto fija |
| `RQ-81` Cambiar unidades con datos históricos | Restricción de edición y variable nueva |
| `RQ-93` Credenciales en texto plano | No se guardan contraseñas de estaciones en esta base |
