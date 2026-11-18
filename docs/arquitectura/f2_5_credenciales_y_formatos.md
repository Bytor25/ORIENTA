# F2.5 Credenciales y formato del mensaje por estación: qué se hizo y qué falta

**Feature:** F2.5 (`HU-2.5.1` a `HU-2.5.5`). **Fecha:** 2026-11-18.
**Estado:** los **formatos** y las **credenciales** están implementados y probados en el servidor (133 pruebas nuevas; 474 en el backend), y se verificaron con la ingesta real, un bróker MQTT en Python y una base SQLite. **La integración con Mosquitto no se ha probado contra un Mosquitto real** y **la interfaz no existe**.
**Código:** `backend/app/formats/` (formatos), `backend/app/stations/dynsec.py` y `broker.py` (credenciales), `backend/app/api/v1/admin_formats.py` y `admin_stations.py` (HTTP). Guía del bróker: `infra/mosquitto/README.md`.

## 1. Endpoints (`/api/v1/admin`, solo administradores)

| Método y ruta | Qué hace | Historia |
|---------------|----------|----------|
| `POST /stations/{id}/credentials/regenerate` (`{"password"}`) | Regenerar credenciales; devuelve las nuevas **una sola vez** | HU-2.5.2 |
| `GET /formats`, `GET /formats/{id}`, `POST /formats` | Listar, consultar y crear formatos | HU-2.5.3 |
| `POST /formats/test` | Probar un formato con un mensaje de ejemplo, sin guardar nada | HU-2.5.4 |
| `GET /formats/{id}/versions`, `POST /formats/{id}/versions`, `POST /formats/{id}/versions/{n}/restore` | Historial, nueva versión y restauración | HU-2.5.5 |
| `PUT /stations/{id}/format` (`{"format_id"}`) | Asignar un formato a una estación (`null` = el base) | HU-2.5.3 |
| `GET /formats/template` | Formato equivalente al base, armado con el catálogo, para empezar uno propio | — |

La creación de la estación (`POST /stations`, F2.3) ya devuelve las credenciales y el tópico (`HU-2.5.1`).

## 2. Criterios de aceptación

| Historia | Criterio | Cómo se cumple | Prueba principal |
|----------|----------|----------------|------------------|
| **HU-2.5.1** | Al crear se generan usuario, contraseña y tópico propios | Contraseña aleatoria de 24 caracteres; tópico `…/stations/{código}/readings` | `test_create_returns_the_credentials_and_topic_once`, `test_each_station_gets_a_distinct_strong_password` |
| | Se muestran una sola vez | Solo en la respuesta de la creación; consultar de nuevo no las trae | `test_regenerate_through_the_api_and_the_visitor_is_rejected` |
| | No se almacenan recuperables | La base guarda solo el usuario y las fechas | `test_the_password_is_not_stored_in_the_database`, `test_the_regenerated_password_is_not_stored` |
| | La estación solo puede publicar en su tópico | **El rol del bróker solo concede publicar en sus dos tópicos** (`DynsecBrokerAdmin`). Comandos probados; **no ejecutados en un Mosquitto** | `test_creating_credentials_installs_a_role_that_only_publishes_in_its_own_topics` |
| **HU-2.5.2** | La advertencia indica que las credenciales dejarán de funcionar | **Interfaz** (pendiente) | — |
| | Contraseña incorrecta: no se regenera | Error 400 en `password`; no se toca el bróker | `test_a_wrong_or_empty_password_does_not_regenerate` |
| | Las anteriores se invalidan y las nuevas se muestran una vez | `setClientPassword` y luego deshabilitar y habilitar al cliente, que cierra la conexión abierta | `test_regenerating_changes_the_password_and_kicks_the_open_connection` (**sin probar en Mosquitto real**) |
| | Alerta con el administrador | `Regeneración de credenciales`; el texto no incluye la contraseña | `test_regeneration_raises_an_informative_alert_with_the_administrator` |
| **HU-2.5.3** | Definir la correspondencia de campos y guardarla para la estación | Formato con rutas JSON; se asigna a la estación | `test_save_a_format_for_a_station` |
| | **Definir el tópico** | **No implementado**: ver decisión 2 | — |
| | Un formato inválido da error y no se aplica | Un error por campo; el catálogo se valida (sensor y variable deben existir y corresponder) | `test_an_invalid_format_is_rejected_and_not_applied`, `test_the_format_must_use_sensors_and_variables_of_the_catalog` |
| | Cada estación interpreta con su formato | La ingesta carga el formato vigente de la estación en cada mensaje | `test_each_station_interprets_its_messages_with_its_own_format` |
| **HU-2.5.4** | *Probar* muestra estación, fecha, valores reconocidos, campos faltantes y errores | `POST /formats/test` | `test_testing_shows_station_date_values_and_what_is_missing` |
| | Un mensaje que no cumple indica qué campo falla | Lista de rutas faltantes y de valores no numéricos | `test_testing_reports_which_field_fails` |
| | No se almacena ninguna lectura | Comprobado contando filas antes y después | `test_testing_stores_no_reading_and_changes_nothing` |
| **HU-2.5.5** | Un formato guardado se aplica a los mensajes siguientes | Desde el siguiente mensaje | `test_messages_after_a_new_version_use_it_and_the_old_shape_is_rejected` |
| | El historial muestra cada versión con fecha y administrador | `GET …/versions` | `test_a_change_creates_a_new_version_and_the_old_one_is_kept` |
| | Un mensaje que no cumple la versión vigente se rechaza y se registra | Rechazo `schema_invalid` con el motivo | ídem |

**Escenarios de validación de la Feature:** el 1 y el 3 están cubiertos en el servidor; el 2 (las anteriores "dejan de funcionar de inmediato") **depende de verificar el bróker real** (`SPK-02`).

## 3. Cómo funciona un formato

```
Mensaje JSON de la estación ──► intérprete (rutas del formato) ──► mensaje normalizado del contrato v1
                                                                        │
                                          validación, almacenamiento y estados: iguales para cualquier formato
```

Ejemplo (estación casera):

```json
{
  "station":   {"path": "id"},
  "timestamp": {"path": "fecha", "format": "%d/%m/%Y %H:%M:%S"},
  "values": [
    {"sensor": "honeywell", "variable": "pm25", "path": "datos.hw.pm25"},
    {"sensor": "honeywell", "variable": "pm10", "path": "datos.hw.pm10"}
  ],
  "errors": [{"sensor": "honeywell", "path": "datos.hw.err"}]
}
```

Se verificó que un formato **equivalente al base** (`GET /formats/template`) da exactamente el mismo resultado que no tener formato: `test_the_template_interprets_a_base_message_like_the_base_format`.

## 4. Decisiones tomadas (revisar con el director)

| # | Decisión | Por qué |
|--:|----------|---------|
| 1 | Las rutas del JSON usan una **sintaxis mínima** (`a.b[0].c`, hasta 8 niveles, sin comodines ni evaluación) | `RQ-130`: que una ruta mal escrita no pueda consumir recursos ni ejecutar nada |
| 2 | **La plantilla de tópico no se configura por formato** | Cambiar el tópico exige suscripciones y permisos del bróker distintos y reabre `RQ-129`. Todas las estaciones publican en el tópico del contrato. Hay que acordar con el PO si `RF-260` debe incluirlo antes de la entrega |
| 3 | Un valor puede ser número, texto numérico (`"8,5"`) o `null`; lo demás se descarta y se avisa | Los firmwares caseros suelen enviar textos |
| 4 | Un patrón de fecha propio se interpreta como **UTC** | Mismo criterio que la marca sin zona horaria (F2.2) |
| 5 | Si **no se reconoce ningún valor**, el mensaje se rechaza; si falta solo alguno, se guarda el resto | Coherente con el manejo de sensores no asignados (F2.2) |
| 6 | Cada cambio crea una **versión nueva**; **restaurar** crea otra versión, nunca borra | `RF-264`, `RG-13` |
| 7 | Una definición guardada que ya no se pueda leer **no se interpreta**: la estación vuelve al formato base y sus mensajes se rechazan | Mejor rechazar que guardar datos mal interpretados |
| 8 | **El formato se lee de la base en cada mensaje** | Simple y correcto; para más estaciones conviene un caché (`RQ-131`) |
| 9 | `LocalBrokerAdmin` es el valor por defecto; `dynsec` se elige con `BROKER_ADMIN=dynsec` | Para poder trabajar sin bróker; **con `local` las estaciones creadas no pueden publicar** y la API lo dice con `broker_synced: false` |
| 10 | El tipo de ACL de publicación es configurable (`publishClientSend` por defecto) | Cambia entre versiones de Mosquitto; verificar en `SPK-02` |

## 5. Lo que falta o no está validado

| Pendiente | Efecto | Quién |
|-----------|--------|-------|
| **Probar contra un Mosquitto real** (`infra/mosquitto/README.md`, lista de 7 verificaciones) | Hasta entonces no se sabe si crear, regenerar, suspender y revocar funcionan con la versión instalada | Estudiantes, `SPK-02` |
| **Interfaz**: V-27 (formularios, prueba, historial) y V-28 (ventana de regeneración) | Sin ella no se puede demostrar al PO | Estudiante 1, con los mockups |
| **Plantilla de tópico por formato** (`RF-260`) | No implementado | Director |
| El *Last Will* y el tópico `status` de las estaciones no se usan todavía | Solo se definieron en el contrato; el estado sale de los mensajes (`RN-34`) | `PA-49` |
| Desconexión de la API con el bróker | Hecho en F2.6: alerta si no se recupera en 60 s | — |
| Caché de formatos | Una consulta por mensaje | Si crece el número de estaciones |
| PostgreSQL con TimescaleDB sin probar | Ver F2.2 | `SPK-03` |

## 6. Cómo probarlo

```powershell
cd backend
python -m pytest                          # 474 pruebas, sin bróker ni PostgreSQL

# Con Mosquitto real: seguir infra/mosquitto/README.md y poner BROKER_ADMIN=dynsec en backend/.env
```
