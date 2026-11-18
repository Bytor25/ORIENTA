# F2.4 Catálogo de sensores y asignación a estaciones: qué se hizo y qué falta

**Feature:** F2.4 (`HU-2.4.1` a `HU-2.4.4`). **Fecha:** 2026-11-18.
**Estado:** el **servidor** está implementado y probado (62 pruebas nuevas; 341 en el backend); **la interfaz no**. Todo sobre SQLite; PostgreSQL con TimescaleDB sigue sin probarse (`SPK-03`).
**Código:** `backend/app/catalog/` (reglas y persistencia) y `backend/app/api/v1/admin_catalog.py` (HTTP).

## 1. Endpoints (`/api/v1`)

| Método y ruta | Qué hace | Quién |
|---------------|----------|-------|
| `GET /admin/sensors`, `GET /admin/sensors/{clave}` | Catálogo con variables, unidades, rango y cantidad de estaciones | Administrador |
| `POST /admin/sensors` | Registrar un sensor con sus variables | Administrador |
| `PATCH /admin/sensors/{clave}` | Editar datos, agregar variables o ajustar su rango, quitar variables, activar o desactivar | Administrador |
| `DELETE /admin/sensors/{clave}` | Eliminar un sensor sin estaciones ni historial | Administrador |
| `GET`/`POST /admin/stations/{id}/sensors`, `DELETE …/sensors/{clave}` | Ver, agregar y retirar los sensores de una estación (V-26) | Administrador |
| `GET /catalog/variables` | Variables disponibles (clave, nombre, símbolo, unidad), para los filtros de las vistas públicas | **Público** |

## 2. Criterios de aceptación

| Historia | Criterio | Cómo se cumple | Prueba principal |
|----------|----------|----------------|------------------|
| **HU-2.4.1** | El catálogo recién desplegado muestra los tres sensores con variables, unidades y cantidad de estaciones | Cargados por la migración 0002 | `test_the_catalog_comes_with_the_three_initial_sensors_and_their_variables`, `test_the_station_count_follows_assignments…` |
| | Una variable muestra su unidad confirmada y su **rango físico** | La unidad sí (`PA-04`). **El rango está vacío**: no hay valores validados (ver sección 4) | `test_each_variable_shows_its_confirmed_unit` |
| **HU-2.4.2** | Registrar un sensor con nombre, fabricante, modelo y variables con unidad | `POST /admin/sensors`; la clave se deduce del nombre corto | `test_register_a_sensor_with_a_new_variable` |
| | Un nombre duplicado muestra el error | Sin distinguir mayúsculas ni espacios | `test_a_duplicate_sensor_name_is_rejected` (3 casos) |
| | Una variable nueva queda disponible en filtros, archivos, umbrales y analítica | Todo lee el catálogo; la lista pública de variables la incluye al instante. **Los filtros, archivos y umbrales como tales son de F3.x y F4.x** | `test_a_new_variable_is_available_for_filters_and_thresholds_without_code_changes`, `test_a_new_sensor_works_end_to_end_without_changing_the_code` |
| **HU-2.4.3** | Un sensor asignado no se elimina y el mensaje dice cuántas estaciones lo usan | 409 con la cantidad | `test_an_assigned_sensor_cannot_be_deleted_and_the_message_says_how_many_stations_use_it` |
| | Un sensor sin estaciones se elimina | Solo si tampoco tiene historial (decisión 3) | `test_a_sensor_without_stations_or_history_can_be_deleted` |
| **HU-2.4.4** | *Sensores* muestra los asignados y permite agregar otros del catálogo | `GET`/`POST …/sensors` | `test_assign_a_sensor_from_the_catalog` |
| | Un sensor retirado conserva sus datos y deja de mostrarse en la estación | La fila se conserva con `retirado_en`; las lecturas no se tocan | `test_retire_a_sensor_keeps_its_readings_and_raises_an_alert` |
| | Alerta *Informative* con el administrador | Una por acción | `test_assign_a_sensor_from_the_catalog` |
| | La plataforma espera los sensores y variables asignados | La ingesta lee la asignación en cada mensaje | `test_the_platform_expects_the_assigned_sensors_in_the_messages` |

**Escenarios de validación de la Feature:** 1 (catálogo inicial), 3 (asignar y retirar) y 4 (no se elimina un sensor asignado) están cubiertos en el servidor. El 2 ("la variable aparece en los filtros, archivos y umbrales") solo se puede comprobar cuando existan esas vistas; la lista pública de variables ya la expone. El "detalle público cambia" del 3 depende de F3.2.

## 3. Decisiones tomadas (revisar con el director)

| # | Decisión | Por qué |
|--:|----------|---------|
| 1 | El **rango físico es por sensor**, no solo por variable | V-25 lo pide por fila de variable y dos sensores pueden medir lo mismo con rangos distintos. Se agregó `sensor_variable.minimo_fisico/maximo_fisico`; si es NULL se usa el de la variable. **La ingesta ya lo aplica** (busca primero el del sensor) |
| 2 | Una variable que ya existe se reutiliza **con su misma unidad**; otra unidad exige otra variable | `RQ-81`: no cambiar el significado de datos históricos |
| 3 | Un sensor con **historial** (asignado antes o con lecturas) **no se elimina**: se desactiva | `RQ-83`. `HU-2.4.3` solo habla de sensores asignados; esto es más estricto y protege la integridad |
| 4 | No se puede quitar a un sensor una variable que ya tiene lecturas | Se perdería su significado (`RQ-81`) |
| 5 | Una estación **conserva al menos un sensor**: no se puede retirar el último | `RQ-58` |
| 6 | Un sensor desactivado no se puede asignar, pero sigue funcionando donde ya estaba | Evita asignaciones nuevas sin romper estaciones existentes |
| 7 | La **clave del sensor** (la del mensaje MQTT) se deduce del nombre corto y debe cumplir el patrón del contrato | Que un sensor nuevo se pueda usar en el mensaje sin pasos extra |
| 8 | Las alertas por acción llevan el administrador por su identificador, no por su nombre | `RN-20`, `RQ-52` |

## 4. Lo que falta o no está validado

| Pendiente | Efecto | Quién |
|-----------|--------|-------|
| **Interfaz** de V-25 y V-26 | Sin ella no se puede demostrar al PO | Estudiante 1, con los mockups |
| **Rangos físicos y valores centinela sin definir** (`PA-04` confirmó las unidades, no los rangos) | La validación por rango **no descarta nada** hasta que se carguen. Cargarlos es un `PATCH` por sensor | Electrónica y Ambiental (`PA-32`, `PA-33`, `PC-09`) |
| **Fabricante** de AM2305B sin definir | El campo queda vacío; Winsen y Honeywell sí se completaron | Confirmar con la hoja técnica |
| Filtros, archivos y umbrales que usen las variables nuevas | Son de F3.x y F4.x; aquí solo se garantiza que el catálogo las ofrece | F3.2, F3.3, F3.6, F4.3 |
| El catálogo no genera alertas al cambiar | La especificación solo lista alertas por acciones sobre estaciones | — |
| PostgreSQL con TimescaleDB sin probar | Ver F2.2 | `SPK-03` |
