# F2.2 Recepción y validación de lecturas: qué se hizo y qué falta

**Feature:** F2.2 (`HU-2.2.1` a `HU-2.2.5`). **Fecha:** 2026-11-18. **Estado:** implementada y probada **sin servidor de base de datos real**; ver sección 4.
**Código:** `backend/app/ingestion/` (lógica) y `backend/app/db/` (SQL y migraciones). **Contrato:** [`contrato_mqtt.md`](contrato_mqtt.md) §6.

## 1. Cómo funciona

```
Bróker ─► MqttSubscriber ─► IngestionPipeline ─► IngestionStore (SQL o memoria)
                                  │                  AlertEpisodes (una alerta por episodio)
                                  └─ timestamps · estados · huecos
ConnectionMonitor (cada 30 s) ─► estaciones sin mensajes ─► NoData + alerta "Tiempo sin conexión"
```

La lógica **no depende de la base de datos**: el pipeline usa tres interfaces (`ports.py`) que implementan `SqlStore` (SQLAlchemy) y `MemoryStore` (pruebas y demostración). Por eso se probó completa antes de tener PostgreSQL.

## 2. Criterios de aceptación

| Historia | Criterio | Cómo se cumple | Prueba |
|----------|----------|----------------|--------|
| **HU-2.2.1** | Cada valor se guarda con estación, sensor, variable y marca de tiempo | Tabla `lectura` en formato largo; los duplicados se ignoran | `test_the_pipeline_stores_readings_in_the_database`, `test_a_repeated_message_does_not_duplicate_rows` |
| | Se conserva el valor original (`RN-32`) | Se guarda el número recibido, sin redondear | `test_the_original_value_is_kept_without_rounding` |
| | Rango de 2 años con agregaciones | Agregados continuos `lectura_hora` y `lectura_dia` en la migración | **Sin probar** (necesita TimescaleDB, `SPK-03`) |
| **HU-2.2.2** | Un mensaje que no cumple el formato se rechaza, no se guarda y se registra el motivo | Esquema JSON del contrato; tabla `mensaje_rechazado` | `test_a_message_that_does_not_follow_the_format_is_rejected_with_a_reason` y 4 más |
| | Una estación no registrada o deshabilitada se rechaza y se registra | Resultado `station_not_registered` o `station_not_listening`, sin alerta (`RN-38`) | `test_an_unregistered_station…`, `test_a_station_that_is_not_listened_to…` |
| | Los sensores no asignados no se almacenan | Se descartan esos valores y se guarda el resto | `test_unassigned_sensors_are_not_stored_but_the_rest_is` |
| | Un rechazo genera una alerta *Informative* | Una por episodio y estación | `test_a_rejected_message_raises_one_informative_alert_per_episode` |
| **HU-2.2.3** | Valor fuera de rango: se marca y se aplica la regla acordada | Regla provisional: **no se guarda** y se registra. Solo si el catálogo define el rango | `test_a_value_outside_the_physical_range_is_not_stored` |
| | Valor centinela o código de error: sensor *Offline*, sin graficar | `null`, `error_code` o centinela del catálogo → *Offline*, no se guarda como medición | `test_a_null_value…`, `test_an_error_code…`, `test_a_sentinel_value…` |
| | La lectura marcada se descarga con la marca | **No cubierto**: depende de la exportación (F3.3) y de decidir si se guarda la lectura marcada (`PC-09`) | — |
| **HU-2.2.4** | ISO 8601 UTC se acepta | Sin cambios, sin marcar | `test_an_iso_timestamp_is_accepted_without_correction` |
| | Formato distinto pero legible: se convierte y se marca | Varios formatos reconocidos (incluidos `26/10/2026 14:30:00`, con desfase horario y segundos desde 1970) | `test_other_legible_formats_are_converted` |
| | Ilegible, futura o muy atrasada: hora de llegada y marca | Tolerancia de 5 minutos | `test_an_unreadable_future_or_old_timestamp_uses_the_arrival_time` |
| | Una sola alerta por episodio | Se abre una vez y se cierra con una marca válida | `test_a_bad_timestamp_episode_raises_a_single_alert_until_it_is_fixed` |
| **HU-2.2.5** | Dos envíos perdidos (> 60 s): hueco "sin datos", sin interpolar | `find_gaps` sobre las llegadas; consulta `SqlStore.gaps` | `test_losing_two_consecutive_sends_is_a_gap`, `test_gaps_are_measured_with_the_arrival_time` |
| | Sin mensajes durante el tiempo de desconexión: pasa a desconectada y se genera la alerta | `ConnectionMonitor`: *NoData* y alerta *Tiempo sin conexión*, una por episodio | `test_a_silent_station_becomes_no_data_with_one_alert` |
| | Usa la hora de llegada, no la marca de la estación | Tabla `recepcion` con la hora de llegada | `test_gaps_are_measured_with_the_arrival_time` |

**Escenarios de validación de la Feature:** los cuatro están cubiertos por `simulator/tests/test_pipeline_integration.py` (simulador → pipeline) y se verificaron con el proceso real de ingesta y un bróker MQTT.

## 3. Decisiones tomadas (revisar con el director)

| # | Decisión | Por qué | Historia o regla |
|--:|----------|---------|------------------|
| 1 | Sensores o variables no asignados: **se descartan solo esos valores** y se guarda el resto | Es lo que dice el criterio de `HU-2.2.2`; evita perder lecturas válidas por un sensor sin registrar. **Cambia** lo que decía el borrador del contrato (rechazar todo el mensaje) | `HU-2.2.2` |
| 2 | Estación no registrada o que no se escucha: se **registra el rechazo pero no hay alerta** | `RN-38` prohíbe alertas sobre estaciones sin escucha; una fuente desconocida podría inundar de alertas | `RN-38`, `RQ-129` |
| 3 | Un mensaje rechazado **no** actualiza el estado ni el último mensaje de la estación | Una estación que solo envía basura sigue sin datos | `RN-15` |
| 4 | Desconexión a los **10 minutos** (configurable) | La especificación v6 fija 10 minutos (`RN-34`). **`HU-2.2.5` dice 5 como propuesta: hay que corregir la historia o la especificación** | `RN-34`, `PA-25` |
| 5 | Una marca **sin zona horaria se interpreta como UTC** y cuenta como corregida | El contrato fija UTC; es ambiguo si la estación usa hora local | `RN-33` |
| 6 | Valor fuera de rango: **no se guarda** | Regla provisional hasta resolver `PC-09`; no contaminar los gráficos | `PC-09`, `PA-33` |
| 7 | Una fila de `recepcion` por mensaje | Medir huecos con la hora de llegada sin agregar 8 bytes a cada uno de los 168 millones de valores | `RN-34` |

## 4. Lo que no está validado ni definido

| Pendiente | Efecto | Quién |
|-----------|--------|-------|
| **PostgreSQL con TimescaleDB no se ha probado.** La capa SQL se probó con SQLite; hypertables, compresión y agregados continuos de la migración 0001 **no se han ejecutado** | Hay que correr `alembic upgrade head` en un servidor real y medir (`SPK-03`) | Estudiantes |
| **Rangos físicos y valores centinela sin definir** en el catálogo | Mientras estén vacíos, no se descarta ningún valor fuera de rango ni se detecta ningún centinela | Electrónica y Ambiental (`PA-32`, `PA-33`, `PC-09`) |
| Formato definitivo y tolerancia de la marca de tiempo (5 min propuesta) | Pueden cambiar `timestamps.py` y el contrato | Electrónica (`PC-02`) |
| Estado *Warning* por **anomalía** de sensores y estaciones | *Warning* por umbrales ya existe (F2.6); por anomalía falta | `PA-31`, `PA-33` |
| Alertas *Informative* por acciones de administradores y *Desconexión con el bróker* | Hechas en F2.3 a F2.6 | — |
| La ingesta corre en el hilo de red del cliente MQTT y escribe en la base de forma síncrona | Suficiente para 5 estaciones (≈ 0,17 mensajes por segundo); habría que usar una cola si crece mucho | — |
| Registrar estaciones en la base de datos (V-14) | Hoy se crean a mano; `python -m app.ingestion` sin base usa `est-001` a `est-005` en memoria | F2.3 |
| Diferencia de 5 y 10 minutos entre `HU-2.2.5` y la especificación | Ver decisión 4 | Director |

## 5. Cómo probarlo

```powershell
cd backend
python -m pytest                      # 129 pruebas, sin bróker ni PostgreSQL
cd ..\simulator
python -m pytest                      # 78 pruebas, incluye la integración simulador → pipeline

# Ingesta en memoria con el simulador (necesita un bróker local sin autenticación)
$env:MQTT_HOST="localhost"; $env:MQTT_PORT="1883"; $env:MQTT_USE_TLS="false"
cd ..\backend; python -m app.ingestion
cd ..\simulator; python -m idi_simulator --host localhost --interval 5 --fault "est-002:bad_timestamp"
```

Con base de datos: configurar `DATABASE_URL`, ejecutar `alembic upgrade head` desde `backend/` y registrar las estaciones y sus sensores.
