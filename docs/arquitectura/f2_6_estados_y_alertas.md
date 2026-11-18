# F2.6 Estados automáticos y alertas: qué se hizo y qué falta

**Feature:** F2.6 (`HU-2.6.1` a `HU-2.6.5`). **Fecha:** 2026-11-18.
**Estado:** el **servidor** está implementado y probado (112 pruebas nuevas; 586 en el backend) y se verificó con la ingesta real, un bróker MQTT en Python, una base SQLite y el simulador. **La interfaz no existe** (V-15, V-16 y V-17) y **la detección de anomalías no está hecha** (`PA-33`). Todo sobre SQLite; PostgreSQL con TimescaleDB sigue sin probarse (`SPK-03`).
**Código:** `backend/app/ingestion/` (umbrales, estados y alertas), `backend/app/alerts/` (lista, vista y detalle), `backend/app/system_config/` (umbrales y parámetros), `backend/app/api/v1/admin_alerts.py` y `admin_config.py`.

## 1. Alcance real

F2.6 necesita una fuente de umbrales y de parámetros, que en la especificación es la vista de Configuración (V-15, F3.6 *Should*). Se implementó **el mínimo de V-15 que F2.6 necesita**: umbrales por variable (con sobrescritura por estación) y los dos parámetros del sistema.

## 2. Endpoints (`/api/v1`)

| Método y ruta | Qué hace | Historia |
|---------------|----------|----------|
| `GET /admin/alerts` (`station_id`, `state`, `seen`, `from`, `to`, `limit`, `offset`) | Lista de la más reciente a la más antigua, con la marca de vista **del administrador actual** | HU-2.6.4 |
| `GET /admin/alerts/unseen-count` | Alertas que **yo** no he visto (el contador de la barra lateral) | HU-2.6.4 |
| `PUT /admin/alerts/{id}/seen` (`{"seen": bool}`) | Marcar como vista o no vista, solo para mí | HU-2.6.4 |
| `GET /admin/alerts/{id}` | Detalle y evidencia; **la marca como vista** | HU-2.6.5 |
| `GET /admin/thresholds`, `PUT`/`DELETE /admin/thresholds/{variable}` | Umbrales globales de advertencia y crítico | HU-2.6.2 |
| `PUT`/`DELETE /admin/stations/{id}/thresholds/{variable}` | Sobrescribir el umbral en una estación | `PA-24` |
| `GET`/`PUT /admin/settings` | Intervalo de actualización y tiempo máximo sin mensajes | HU-2.6.1 |
| `GET /config/refresh` | Intervalo de actualización, **público**, para mapa, listado y detalle | `RF-15`, `RF-141` |

Además, la estación del administrador ahora incluye `alert_level` (`Ninguno`, `Warning`, `Critical`), el dato que usará el mapa.

## 3. Criterios de aceptación

| Historia | Criterio | Cómo se cumple | Prueba principal |
|----------|----------|----------------|------------------|
| **HU-2.6.1** | Un sensor sin datos o con centinela queda *Offline* | Ya en F2.2; un sensor asignado que no envía nada también | `test_an_assigned_sensor_that_sends_nothing_is_offline` |
| | Un sensor sobre un umbral queda *Warning*; si no, *Ok* | Se calcula en cada mensaje. **Por anomalía: no implementado** (`PA-33`) | `test_a_sensor_over_a_threshold_is_warning_and_so_is_the_station` |
| | Estación: *Error* si algún sensor está *Offline*; si no *Warning*; si no *Active* | Prioridad de `RN-15`; *Error* gana a *Warning* | `test_an_offline_sensor_makes_the_station_error_even_with_another_in_warning` |
| | Se refleja según el intervalo configurado | `GET /config/refresh`. **Que la interfaz lo use es de F3.1 y F3.2** | `test_the_refresh_interval_is_public_and_follows_the_setting` |
| **HU-2.6.2** | Sobre la advertencia sin superar el crítico: alerta *Warning* | Supera = **mayor que** el umbral (`RN-10`) | `test_a_value_over_the_warning_threshold_raises_a_warning_alert` |
| | Sobre el crítico: alerta *Critical* | ídem | `test_a_value_over_the_critical_threshold_raises_a_critical_alert` |
| | Sin umbrales no hay alerta | Sin umbral definido la variable no alerta | `test_a_variable_without_thresholds_does_not_alert` |
| **HU-2.6.3** | Las acciones sobre estaciones generan alerta con administrador, fecha y hora | Hecho en F2.3 a F2.5 (crear, editar, habilitar, deshabilitar, mostrar, eliminar, sensores, credenciales) | `test_every_state_action_raises_an_informative_alert` y similares |
| | Los problemas generan alerta sin repetirse en el episodio | Tiempo sin conexión, mensaje inválido y marca corregida (F2.2). **Desconexión con el bróker**: se abre una alerta si no se recupera en 60 s | `test_the_broker_link_alert_opens_once_after_the_grace_period_and_closes_on_reconnect` |
| | Una *Informative* explica qué se encontró | `descripcion` y, según el tipo, información adicional (por ejemplo el fragmento rechazado) | `test_an_informative_alert_can_carry_extra_information` |
| | **Anomalía en un sensor** | **No implementado**: sus criterios no están definidos (`PA-33`) | — |
| **HU-2.6.4** | Una tarjeta por alerta con estado, tipo, estación, fecha y usuario, la más reciente primero | `GET /admin/alerts` | `test_the_list_is_newest_first_with_all_the_card_fields` |
| | Filtros por estación, estado, vista o no vista y fechas | Parámetros de la consulta | `test_filter_by_station_state_and_dates`, `test_filter_by_seen_and_unseen` |
| | La marca de vista cambia solo para mí | Tabla `alerta_vista` por administrador | `test_the_seen_mark_is_individual`, `test_http_the_mark_is_per_administrator` |
| | El contador muestra cuántas faltan | `GET /admin/alerts/unseen-count` | `test_new_alerts_raise_the_counter` |
| | No se envía por correo ni *push* | No existe ningún envío | — |
| **HU-2.6.5** | Abrir el detalle la marca como vista | `GET /admin/alerts/{id}` | `test_opening_the_detail_marks_it_seen_only_for_me` |
| | *Warning* y *Critical*: tabla con los últimos 10 registros | **Foto fija** tomada al generar la alerta, en la banda correspondiente | `test_warning_and_critical_show_the_evidence_table` |
| | *Informative*: explicación, sin tabla | `evidence_table` es nulo | `test_an_informative_alert_has_an_explanation_and_no_table` |
| | Estación eliminada: el enlace lleva a V-18 | `station.deleted = true` en la respuesta | `test_a_deleted_station_is_flagged_so_the_link_goes_to_the_deleted_list` |

**Escenarios de validación de la Feature:** el 1 (cambia sola de *Active* a *Warning* o *Error*), el 2 (supera el umbral, hay alerta y sube el contador), el 3 (abrir, ver la evidencia, vista solo para mí) y el 4 (acciones con administrador) están cubiertos en el servidor y verificados de punta a punta. Falta la interfaz para demostrarlos.

## 4. Decisiones tomadas (revisar con el director)

| # | Decisión | Por qué |
|--:|----------|---------|
| 1 | **Una alerta por sensor y variable**, no por estación | V-17 pide la tabla "del sensor en la estación". Consecuencia: `pm25` lo miden Winsen y Honeywell, así que superar el umbral genera **dos** alertas. Hay que confirmar con Ambiental si es lo deseado |
| 2 | **Un episodio por alerta**: se abre al superar el umbral y se cierra al volver a lo normal | Propuesta por defecto de `PA-34` (abierto) |
| 3 | Si el nivel cambia (*Warning* a *Critical* o al revés), se **cierra la anterior y se abre la nueva** | Cada nivel es una alerta con su propia evidencia |
| 4 | Si el sensor deja de reportar, la alerta **sigue abierta** | Sin lectura nueva no hay información para cerrarla |
| 5 | La evidencia es una **foto fija** de los últimos 10 registros en la banda, tomada al generar la alerta | `RQ-76`, `PA-47` (propuesta) |
| 6 | Un valor **igual** al umbral no lo supera | `RN-10` dice "supera" |
| 7 | El umbral es **por variable**, con sobrescritura **por estación** | Propuesta por defecto de `PA-24` (abierto) |
| 8 | El nivel de la estación (color del mapa) es el **más alto entre sus variables**, calculado con la **última lectura** | Propuestas por defecto de `PA-56` (a) y (b) |
| 9 | Valores permitidos: tiempo sin mensajes entre 120 s y 86 400 s; intervalo de actualización entre 5 s y 3 600 s | `PA-25` abierto; el mínimo de 120 s son cuatro envíos de 30 s (`RQ-127`) |
| 10 | El nombre del administrador de una alerta es nulo si su cuenta se anonimizó | `RN-20`, `PA-40`: la vista debe mostrar "Usuario no disponible" |
| 11 | El tiempo sin mensajes se **lee de la configuración** en cada revisión | Cambiarlo en V-15 surte efecto sin reiniciar |

## 5. Lo que falta o no está validado

| Pendiente | Efecto | Quién |
|-----------|--------|-------|
| **Anomalías** (`PA-33`): criterios cuantitativos de valores extremos, negativos, cambios abruptos | No hay alerta *Anomalía* ni estado *Warning* por anomalía. Es una de las dos formas de *Warning* de un sensor | Ambiental (`PA-33`) |
| **Umbrales sin valores**: ninguna variable trae umbrales | **No habrá alertas por umbral** hasta que Ambiental los entregue (`PA-24`, `S-05`); el mapa no tendrá color | Ambiental |
| **Interfaz**: V-15, V-16 y V-17, y el contador de la barra lateral | Sin ella no se puede demostrar al PO | Estudiante 1, con los mockups |
| **Color del mapa** (`PA-56`): huecos cortos, sensor sin datos, color de *Inactive* | Solo se calcula el nivel; cómo se pinta es de F3.1 | Ambiental y director |
| **Desincronización entre la API y el bróker** (`PA-49`, `RQ-128`) | Solo se detecta la desconexión; no hay señal clara de desincronización | Estudiantes |
| La interfaz debe **refrescar con el intervalo** configurado | Se expone, falta usarlo | F3.1, F3.2 |
| Las alertas de la lista incluyen **todas** las alertas informativas de las acciones | La lista puede crecer sin retención (`RQ-72`, `PA-47` abierto) | Director |
| PostgreSQL con TimescaleDB sin probar | Ver F2.2 | `SPK-03` |

## 6. Cómo probarlo

```powershell
cd backend
python -m pytest                          # 586 pruebas

# Con la aplicación: definir un umbral y mirar las alertas (desde /docs, tras iniciar sesión)
#   PUT /api/v1/admin/thresholds/pm25   {"warning": 35, "critical": 75}
#   luego publicar con el simulador:    --override pm25=80
#   GET /api/v1/admin/alerts/unseen-count   y   GET /api/v1/admin/alerts
```
