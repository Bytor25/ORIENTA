# Contrato de integración MQTT

**Proyecto:** Plataforma web de monitoreo de calidad del aire (IDI-FR-05).
**Documento:** DOC-10. **Historia:** HU-2.1.1 *Especificación del contrato de integración MQTT*.
**Versión del contrato:** `v1`. **Versión del documento:** 0.1, **borrador para Ingeniería Electrónica**.
**Fecha:** 2026-11-18.
**Estado:** **no está acordado.** Electrónica aún no lo ha revisado ni aceptado (`PA-50`, `PC-02`, `Q-31`). Es la propuesta del equipo de desarrollo para cerrar esos puntos.
**Fuentes de verdad:** [`contracts/mqtt/reading.schema.json`](../../contracts/mqtt/reading.schema.json) (estructura del mensaje) y [`contracts/mqtt/examples/`](../../contracts/mqtt/examples/). Si este documento y el esquema difieren, **manda el esquema**.
**Relacionado con:** `RN-28`, `RN-29`, `RN-33`, `RN-34`, `RN-38`, `RNF-09`, `PA-32`, `PA-49`, `PA-50`, `S-02`, `S-03`; `ADR-0007` (bróker), `modelo_datos.md`.

> **Lo que sí está decidido por el proyecto** (no es propuesta): protocolo MQTT; un mensaje cada 30 s con las lecturas de todos los sensores; el mensaje lleva el código de la estación, la marca de tiempo, el identificador de cada sensor y los valores; la marca la pone la estación; si la marca no sirve se usa la hora de llegada y se marca como corregida; sin reenvío de datos tras una desconexión; hueco "sin datos" a los 60 s y desconexión a los 10 minutos medidos con la hora de llegada.
> **Lo que propone este borrador** está marcado *(propuesto)*.

---

## 1. Visión general

```
Estación ──MQTT sobre TLS (8883), usuario y contraseña propios──► Bróker ──suscripción──► Plataforma
```

- Cada estación se conecta con **sus propias credenciales** y solo puede publicar en **su** tópico (`RNF-09`, `RN-28`).
- La plataforma se suscribe a las lecturas de **todas** las estaciones con un comodín.
- Hay un **formato base**, descrito por el esquema JSON. Cada estación puede tener un formato propio configurado en la plataforma (V-27, `RN-29`); en la primera versión todas usan el base.
- Los datos de una estación sin conexión **no se guardan en la estación ni se reenvían** (pérdida aceptada, `RN-34`).

---

## 2. Tópicos

| Tópico | Quién publica | Quién lee | Uso |
|--------|---------------|-----------|-----|
| `idi-fr-05/v1/stations/{station}/readings` | La estación `{station}` | La plataforma | Lecturas (obligatorio) |
| `idi-fr-05/v1/stations/{station}/status` | La estación `{station}` | La plataforma | Estado de conexión: `online` / `offline` *(propuesto, opcional)* |

- `{station}` es el **código de la estación**: minúsculas, números y guion, de 3 a 32 caracteres, que empieza por letra o número (`^[a-z0-9][a-z0-9-]{2,31}$`). Ejemplos: `est-001`, `casera-07`. **Lo asigna la plataforma** al crear la estación y se entrega junto con las credenciales (`RF-134`).
- La versión del contrato va en el tópico (`v1`) y en el mensaje (`"v": 1`). Un cambio incompatible crea `v2` y una convención nueva de tópico; ambos conviven durante la migración.
- **Filtro de la plataforma:** `idi-fr-05/v1/stations/+/readings`.
- La plantilla de tópico **no es configurable por estación en la primera versión** *(propuesto)*. La opción de V-27 de cambiar la plantilla (`RF-260`) queda para una versión posterior, porque cambia las listas de control de acceso del bróker y las suscripciones (`RQ-129`).

> **Diferencia con la especificación:** V-27 da como ejemplo `estaciones/{id_estacion}/lecturas`. Este borrador usa la convención en inglés con versión del documento fundacional (`INC-08`).

### 2.1 Calidad del servicio

| Parámetro | Valor *(propuesto)* | Razón |
|-----------|---------------------|-------|
| QoS de lecturas | **1** (al menos una vez) | Entrega con confirmación; los duplicados se descartan por la clave única de la lectura (`modelo_datos.md` §3.4) |
| Retención (`retain`) | **No** | Una lectura vieja no debe aparecer como nueva al reconectar la plataforma |
| QoS y retención de `status` | 1, **con** retención | Una plataforma que se conecta después ve el último estado |
| Última voluntad (*Last Will*) | `offline` en `status` | El bróker avisa si la estación cae sin despedirse. **No se usa para calcular el estado** de la estación: eso lo hace el tiempo máximo sin mensajes (`RN-34`) |
| Tamaño máximo del mensaje | **4 KB** | Un mensaje con los tres sensores iniciales mide unos 300 bytes |
| Frecuencia | Un mensaje cada **30 s** (`S-07`) | Contextualización §1.4 |

> **Pregunta para Electrónica:** si la librería MQTT del firmware solo permite QoS 0 (como algunas librerías comunes de Arduino), el contrato **acepta QoS 0**. Se perderían algunos mensajes, lo que ya está aceptado (`RN-34`), pero habría que medirlo.

---

## 3. Seguridad

| Aspecto | Regla | Origen |
|---------|-------|--------|
| Cifrado | TLS en el puerto **8883**; la estación **verifica el certificado** del bróker | `RNF-09` |
| Autenticación | Usuario y contraseña **por estación**, generados por la plataforma al crear la estación o al regenerar sus credenciales; se muestran **una sola vez** | `RN-28`, `RF-134`, `RF-270` |
| Autorización | Cada usuario solo puede **publicar** en `…/stations/{su station}/readings` y `…/status`; no puede suscribirse a nada | `RNF-09` |
| Identidad | El código de la estación en el tópico, el campo `station` del mensaje y el usuario del bróker **deben coincidir**; no basta el tópico | `RQ-129` |
| Regeneración | Regenerar las credenciales invalida las anteriores: la estación pierde la conexión hasta reconfigurarse | `RN-28`, `RQ-92` |
| Secretos | Las credenciales no van en el repositorio ni en el firmware público | `RQ-93` |

*(Propuesto)* Durante un periodo corto después de regenerar, el bróker podría aceptar ambas credenciales para dar tiempo a reconfigurar (`RQ-92`); se decide en `SPK-02`.

---

## 4. Mensaje de lecturas

### 4.1 Estructura

```json
{
  "v": 1,
  "station": "est-001",
  "ts": "2026-11-18T14:30:00Z",
  "sensors": {
    "winsen":    { "temperature": 24.1, "humidity": 61.2, "co2": 612, "co": 0.4,
                   "o3": 0.02, "ch2o": 0.01, "no2": 0.03, "tvoc": 0.12,
                   "pm10": 14, "pm25": 9, "pm1": 6 },
    "honeywell": { "pm10": 13, "pm25": 8, "pm1": 5 },
    "am2305b":   { "temperature": 24.3, "humidity": 60.8 }
  }
}
```

| Campo | Tipo | Obligatorio | Descripción |
|-------|------|:-----------:|-------------|
| `v` | entero | Sí | Versión del contrato. Debe ser `1` |
| `station` | texto | Sí | Código de la estación (sección 2) |
| `ts` | texto | Sí | Marca de tiempo de la lectura (sección 5) |
| `sensors` | objeto | Sí | Lecturas por sensor; mínimo un sensor |
| `sensors.{sensor}` | objeto | Sí | Variables del sensor. La clave es el identificador del sensor del catálogo |
| `sensors.{sensor}.{variable}` | número o `null` | Según el sensor | Valor de la variable en su unidad. `null` = lectura no disponible |
| `sensors.{sensor}.error_code` | entero ≥ 0 | No | Código de error del sensor. `0` o ausente = sin error |

El mensaje no admite otros campos en el nivel principal.

### 4.2 Identificadores de sensores y variables

Los identificadores salen del catálogo (V-25) y deben coincidir con los asignados a la estación (V-26). Para los sensores iniciales:

| Sensor (`sensors.{sensor}`) | Modelo | Variables |
|-----------------------------|--------|-----------|
| `winsen` | Winsen ZPHS01B | `temperature`, `humidity`, `co2`, `co`, `o3`, `ch2o`, `no2`, `tvoc`, `pm10`, `pm25`, `pm1` |
| `honeywell` | Honeywell HPMA115S0-XXX | `pm10`, `pm25`, `pm1` |
| `am2305b` | AM2305B | `temperature`, `humidity` |

| Variable | Unidad | Nombre en la especificación |
|----------|--------|-----------------------------|
| `temperature` | °C | Temperatura |
| `humidity` | % HR | Humedad |
| `co2` | ppm | CO₂ |
| `co` | ppm | CO |
| `o3` | ppm | O₃ |
| `ch2o` | mg/m³ | CH₂O (formaldehído) |
| `no2` | ppm | NO₂ |
| `tvoc` | mg/m³ | TVOC |
| `pm10`, `pm25`, `pm1` | µg/m³ | PM10, PM2.5, PM1 |

Las unidades son las validadas con las hojas técnicas (`PA-04`). **Los valores se envían en esas unidades, sin conversión.** Un sensor nuevo se agrega al catálogo con sus variables y unidades sin cambiar la plataforma (`S-04`).

Una estación puede tener un subconjunto de sensores (`RN-01`): no tiene que enviar los tres.

### 4.3 Sensor con falla *(propuesto; depende de `PA-32`)*

El valor `-1` **no** es válido como código de falla, porque −1 °C es una temperatura real. En su lugar:

| Situación | Cómo se reporta |
|-----------|-----------------|
| El sensor no entrega una variable | Esa variable va en `null` |
| El sensor reporta un código de error | `"error_code": <entero>` y las variables en `null` |
| El sensor no responde en absoluto | Puede omitirse del mensaje (la plataforma lo marca *Offline* al no recibir datos) o enviarse con todas sus variables en `null` |

Ejemplo: [`valid/02_sensor_con_falla.json`](../../contracts/mqtt/examples/valid/02_sensor_con_falla.json).

**Pendiente:** la matriz de códigos de error por sensor (`PA-32`, `Q-34`): qué entrega cada sensor (Winsen ZPHS01B, Honeywell, AM2305B) cuando falla y cómo se traduce a un código.

---

## 5. Marca de tiempo

La pone la **estación** con su reloj de hardware (dispositivo por definir, `S-02`).

| Aspecto | Regla |
|---------|-------|
| Formato esperado | ISO 8601 en UTC con sufijo `Z`, con segundos y fracción opcional de hasta 3 dígitos: `2026-11-18T14:30:00Z` *(propuesto como referencia, `RN-33`)* |
| Qué exige el esquema | Solo que `ts` sea un texto. **El formato lo trata la plataforma, no el esquema**: el mensaje no se rechaza por una marca extraña |
| Formato distinto pero legible | La plataforma lo **convierte** (por ejemplo `2026-11-18 14:30:00` o `2026-11-18T09:30:00-05:00`) |
| Marca ilegible, o desajustada | La lectura se guarda con la **hora de llegada** al servidor, se marca como **corregida** y se genera **una sola alerta por episodio**, que se mantiene hasta que la estación envíe marcas válidas |
| Tolerancia | Una marca que difiera de la hora de llegada en **más de 5 minutos** (adelantada o atrasada) se considera desajustada *(propuesto, `PC-02`, `Q-33`)* |
| Sincronización | La estación debe poner su reloj en hora (por ejemplo NTP al conectarse a WiFi) *(`S-02`, `RQ-144`)* |

Ejemplos de marcas problemáticas: [`examples/timestamp/`](../../contracts/mqtt/examples/timestamp/).

> **La marca de la estación no se usa para medir huecos ni desconexiones.** Eso lo hace el servidor con la hora de llegada, porque la marca puede estar mal (`RN-34`).

---

## 6. Qué hace la plataforma con cada mensaje

Orden de las comprobaciones y resultado:

| # | Comprobación | Si falla |
|--:|--------------|----------|
| 1 | El tópico cumple el contrato (versión y código de estación válidos) | Se descarta y se registra |
| 2 | El código del tópico, el campo `station` y el usuario del bróker coinciden | **Rechazado** |
| 3 | La estación está registrada y se está escuchando (`NoData`, `Active`, `Warning` o `Error`) | Se descarta **sin guardar** (`RN-38`) |
| 4 | El texto es JSON y cumple el formato de la estación (el esquema base) | **Rechazado** |
| 5 | Los sensores y variables están asignados a la estación | **Aceptado en parte**: los sensores y variables **no asignados se descartan** y el resto se guarda (`HU-2.2.2`); se registra el descarte y se genera una alerta *Informative* por episodio. Si **ningún** sensor está asignado, se rechaza el mensaje |
| 6 | La marca de tiempo es interpretable y está dentro de la tolerancia | **Aceptado, corregido**: hora de llegada y marca *corregida* (`RN-33`) |
| 7 | Los valores están dentro del rango físico del catálogo | El valor fuera de rango **no se guarda** *(regla provisional, `PC-09`; `PA-33`)*. **Solo se aplica si el catálogo define el rango**; hoy los rangos están sin definir |
| 8 | `null` o `error_code`, o un valor centinela del catálogo | Se registra la falla del sensor (estado *Offline*, `RN-16`, `PA-32`) y esa variable **no se guarda como medición**. Un sensor asignado que no envía nada también queda *Offline* |

**Mensajes rechazados:** se guardan con un fragmento truncado (512 bytes), el motivo y la hora, con retención corta (7 días) y límite de filas (`modelo_datos.md` §3.6), y generan una alerta *Informative* de mensaje inválido, **una por episodio**. No se reenvían ni se corrigen. **Excepción:** un mensaje de una estación **no registrada** o que **no se escucha** (deshabilitada, oculta o eliminada) se registra pero **no genera alerta** (`RN-38`, `RQ-129`).

**Qué se actualiza con un mensaje válido:** el estado de los sensores y de la estación (`RN-15`), la hora del último mensaje (con la hora de llegada) y la fila de recepción. Un mensaje rechazado **no** actualiza el estado ni la hora del último mensaje: una estación que solo envía mensajes inválidos sigue sin datos.

**Duplicados:** una lectura con la misma estación, sensor, variable y marca de tiempo que otra ya guardada se ignora (consecuencia del QoS 1).

**Cálculos derivados** (estado de la estación, color del mapa, alertas) los hace la plataforma al llegar cada lectura; la estación no envía ningún estado.

### 6.1 Huecos y desconexión (medidos por el servidor)

| Situación | Regla | Origen |
|-----------|-------|--------|
| Más de 60 s sin mensajes | Periodo "sin datos", sin interpolar | `RN-34` |
| Más de 10 minutos sin mensajes (configurable, V-15) | Desconexión: la estación pasa a *NoData* y se genera la alerta *Tiempo sin conexión* | `RN-34`, `PA-25` |
| Estación recién creada o habilitada | *NoData* hasta el primer mensaje | `RN-15` |
| Desconexión entre la plataforma y el bróker | La plataforma lo detecta y genera la alerta *Desconexión con el bróker* | `PA-49` |

---

## 7. Formatos propios por estación

Cada estación puede publicar un JSON distinto (por ejemplo, estaciones caseras de los administradores). En V-27 el administrador define la correspondencia entre los campos del JSON y los datos que necesita la plataforma (estación, marca de tiempo, valor de cada variable, código de error).

- **Implementado (F2.5):** una estación usa el **formato base** de este documento o **un formato propio** que el administrador define y asigna (V-27). El formato dice dónde está cada dato dentro del JSON: la estación (opcional), la marca de tiempo (con su patrón, o `auto`), el valor de cada variable por sensor y el código de error de cada sensor. Las rutas se escriben como `datos.hw.pm25` o `lista[0].v`: sin comodines ni evaluación de código, hasta 8 niveles.
- **Qué se acepta como valor:** un número, un texto numérico (`"8,5"` se lee como 8,5) o `null` (lectura no disponible). Un valor verdadero/falso, una lista o un texto no numérico se **descarta y se avisa**; no se guarda.
- **Si una ruta no se encuentra**, esa variable falta; un sensor sin ningún valor queda *Offline*. Si **no se reconoce ningún valor**, el mensaje se rechaza indicando qué rutas faltan.
- **Versiones:** cada cambio es una versión nueva (con fecha y administrador); las anteriores no se editan y se puede restaurar una. Un mensaje que no cumple la versión vigente se rechaza y se registra.
- **Prueba antes de guardar:** el administrador pega un mensaje de ejemplo y ve lo que se reconocería, lo que falta y lo que falla, **sin guardar ninguna lectura**.
- **Todavía no:** la **plantilla de tópico** por formato (`RF-260`). Todas las estaciones publican en el tópico del contrato; cambiarlo exige suscripciones y permisos del bróker distintos (`RQ-129`).
- **Cualquiera sea el formato**, la plataforma lo convierte internamente a la misma representación (estación, instante, sensor, variable, valor) antes de validarla y guardarla; por eso los datos simulados y los reales se tratan igual.
- Una estación con formato propio sigue sujeta a la seguridad de la sección 3 y a la regla de identidad.

---

## 8. Pruebas del contrato

| Qué | Cómo |
|-----|------|
| Estructura de los mensajes | Los ejemplos de `contracts/mqtt/examples/` se validan contra el esquema (`valid/` pasa, `invalid/` falla, `timestamp/` es válido en estructura) |
| Estaciones | El **simulador** (`simulator/`) publica con este contrato; ver su `README` |
| Fallos | El simulador reproduce: estación sin conexión, marca de tiempo alterna o ilegible, mensaje malformado y sensor con falla |
| Plataforma | El suscriptor del backend (`backend/app/ingestion/`) recibe los mensajes; la validación de la sección 6 se implementa en F2.2 |
| Datos reales | El paso de datos simulados a reales **no debe exigir cambios** en la plataforma (`S-03`). Se verifica con la primera estación real (`HT-07`) |

---

## 9. Preguntas para Ingeniería Electrónica (cierre de `PA-50` y `PC-02`)

Respuesta pedida para el **viernes 2026-11-20** (`cronograma_proyecto.md`); si no hay respuesta, se avanza con este borrador y los cambios se aíslan en V-27.

| # | Pregunta | Propuesta de este borrador |
|--:|----------|----------------------------|
| 1 | ¿La estructura del mensaje (`v`, `station`, `ts`, `sensors`) y las claves de variables son aceptables para el firmware? | Sección 4 |
| 2 | ¿Qué reloj se usará y cómo se pone en hora? ¿Qué formatos de marca produce? | ISO 8601 en UTC con `Z`; NTP al conectarse (`Q-32`) |
| 3 | ¿Es aceptable una tolerancia de 5 minutos entre la marca y la hora de llegada? | 5 minutos (`Q-33`) |
| 4 | ¿Qué QoS soporta la librería MQTT del firmware? | QoS 1; se acepta QoS 0 |
| 5 | ¿Puede la estación verificar el certificado TLS del bróker (necesita el certificado de la autoridad)? | TLS con verificación |
| 6 | ¿Qué devuelve cada sensor cuando falla y cómo se traduce a un código? (`PA-32`, `Q-34`) | `null` y `error_code`; matriz por definir |
| 7 | ¿Todos los sensores van siempre en el mismo mensaje? (`Q-35`) | Sí, en un mensaje cada 30 s |
| 8 | ¿Soporta el firmware la última voluntad y el tópico `status`? | Opcional |
| 9 | ¿Cómo se carga el código de estación, el usuario y la contraseña en cada estación, y cómo se reconfigura tras regenerar credenciales? | Configuración local por estación |
| 10 | Al perder la conexión, ¿qué hace la estación? (Se acepta que no reenvíe lo perdido.) | Reintenta con espera creciente y retoma el envío normal |

**Aceptación:** cuando Electrónica acepte este contrato (o su versión corregida), se registra en el acta del Release y el contrato se versiona (`v1`) en `/docs` y `/contracts`.

---

## 10. Cambios al contrato

| Tipo de cambio | Efecto | Qué se hace |
|----------------|--------|-------------|
| Agregar una variable o un sensor | Compatible | Se registra en el catálogo (V-25); no cambia el contrato |
| Agregar un campo opcional al mensaje | Compatible dentro de `v1` si no cambia el significado | Se actualiza el esquema y este documento |
| Cambiar la estructura, los tópicos o el significado de un campo | **Incompatible** | Se crea `v2` y se migra por etapas |
| Cambiar la convención de tópicos | Incompatible | Ídem; se registra en `gestion_cambios.md` |

Todo cambio se registra en `gestion_cambios.md` (`ADR-0021`) y se actualizan el esquema, los ejemplos y el simulador.
