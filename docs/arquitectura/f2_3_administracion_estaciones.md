# F2.3 Administración de estaciones: qué se hizo y qué falta

**Feature:** F2.3 (`HU-2.3.1` a `HU-2.3.6`). **Fecha:** 2026-11-18.
**Estado:** el **servidor** (API, reglas, base de datos y pruebas) está implementado; **la interfaz de usuario no**. Hay 150 pruebas nuevas y se verificó con un servidor real (`uvicorn`), migraciones por línea de comandos y `curl`, sobre SQLite.
**Código:** `backend/app/stations/` (reglas y persistencia), `backend/app/auth/` (acceso), `backend/app/api/v1/admin_stations.py` y `auth.py` (HTTP).

## 1. Alcance real

F2.3 depende del inicio de sesión (F3.4): la eliminación exige verificar la contraseña y todo debe restringirse a administradores. Por eso se implementó **el mínimo de F3.4 que F2.3 necesita**:

| Incluido de F3.4 | No incluido (sigue pendiente) |
|------------------|-------------------------------|
| Inicio y cierre de sesión; sesión en el servidor; cookie `HttpOnly` y `SameSite` | **Límite de intentos y bloqueo** contra fuerza bruta (`RQ-05`) |
| Contraseñas con Argon2id y política `RN-14` | Recuperación (V-10), cambio (V-21) y activación (V-36) de contraseña |
| Vencimiento por inactividad y absoluto | Registro de otros administradores (V-13, V-33 a V-35) |
| Creación del primer administrador por línea de comandos (`RQ-125`) | Uso del correo de recuperación (`ADR-017`) |

## 2. Endpoints (`/api/v1`)

| Método y ruta | Qué hace | Historia |
|---------------|----------|----------|
| `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | Sesión de administrador | HU-3.4.1, 3.4.2 |
| `POST /admin/stations` | Crear estación; devuelve las credenciales **una sola vez** | HU-2.3.1 |
| `GET /admin/stations`, `GET /admin/stations/{id}` | Listado del administrador (con ocultas, sin eliminadas) y detalle, con la etiqueta del botón de estado | HU-2.3.4, 2.3.6 |
| `PATCH /admin/stations/{id}` | Editar nombre, ubicación y descripción, con versión | HU-2.3.3 |
| `POST /admin/stations/{id}/disable` (`{"hide": bool}`), `/enable`, `/show` | Deshabilitar (con o sin ocultar), habilitar y mostrar | HU-2.3.4 |
| `POST /admin/stations/{id}/delete` (`{"reason","password"}`) | Eliminación lógica | HU-2.3.5 |
| `GET /admin/geocode?q=`, `GET /admin/geocode/reverse?lat=&lon=` | Dirección ↔ coordenadas | HU-2.3.2 |

El primer administrador se crea con `python -m app.auth.create_admin --name … --email …` (la contraseña se pide por consola; **no hay contraseña por defecto**).

## 3. Criterios de aceptación

| Historia | Criterio | Cómo se cumple | Prueba principal |
|----------|----------|----------------|------------------|
| **HU-2.3.1** | Crear con nombre, ubicación, descripción, sensores y red | `POST /admin/stations`; red solo `wifi` (LoRa, `PA-51`) | `test_create_leaves_the_station_in_no_data_with_its_sensors` |
| | Queda en estado *Active* y se muestran credenciales y tópico una sola vez | Queda en ***NoData***, ver decisión 1. Credenciales y tópico se devuelven solo en la creación; no se guardan | `test_create_returns_the_credentials_and_topic_once`, `test_the_password_is_not_stored_in_the_database` |
| | Alerta *Informative* con el administrador | `alerta.administrador_id`; el texto no lleva el nombre | `test_create_raises_an_informative_alert_with_the_administrator` |
| | Un campo obligatorio vacío da error y no se crea | Un error por campo; nada se crea ni se toca el bróker | `test_invalid_data_is_rejected_per_field_and_nothing_is_created` (12 casos) |
| **HU-2.3.2** | Dirección → coordenadas; coordenadas → dirección | `GET /admin/geocode` y `/reverse` con Nominatim (decisión 5) | `test_address_to_coordinates`, `test_coordinates_to_address_and_no_result` |
| | Seleccionar un punto en el mapa | **Es interfaz**: el servidor ya valida y guarda las coordenadas y la dirección | — |
| | Corregir la dirección a mano | La dirección se guarda y edita como texto libre | `test_the_address_can_be_corrected_by_hand` |
| **HU-2.3.3** | Editar y que se actualice el detalle público | `PATCH` con control de versión. **El detalle público aún no lee de esta base** (decisión 6) | `test_edit_changes_name_description_and_location` |
| | Alerta con el administrador; *Cancelar* no guarda | Alerta por acción. *Cancelar* es interfaz | `test_edit_changes_name_description…` |
| **HU-2.3.4** | *Active*/*Warning*/*Error* → *Inactive* o *Hidden* | Una sola máquina de estados con todas las transiciones | `test_station_state_machine.py` (35 casos) |
| | *Hidden* no se habilita directamente; *Mostrar* → *Inactive*; *Habilitar* → estado automático | Error 409 con el motivo; *Habilitar* deja *NoData* hasta el primer mensaje | `test_a_hidden_station_must_be_shown_before_it_is_enabled` |
| | Etiqueta del botón y alerta | `action_label` en cada respuesta; una alerta por acción | `test_every_state_action_raises_an_informative_alert` |
| | Se deja de escuchar la estación (`RN-38`) | La ingesta ya descarta lo de estaciones no escuchadas; se retira el permiso en el bróker (interfaz `BrokerAdmin`) | `test_a_disabled_station_stops_being_listened_to_and_resumes_when_enabled` |
| **HU-2.3.5** | Motivo o contraseña vacíos: no se elimina | Error por campo (el botón deshabilitado es interfaz) | `test_delete_requires_a_reason_and_a_password` |
| | Contraseña incorrecta: error y no se elimina | Error 400 en el campo `password` | `test_a_wrong_password_does_not_delete` |
| | *Deleted*, fuera del mapa y del listado; fecha, administrador y motivo | `eliminada_en`, `eliminada_por`, `motivo_eliminacion` | `test_a_valid_delete_marks_it_deleted_with_date_administrator_and_reason` |
| | Datos históricos conservados; alerta | Las lecturas siguen en la base | `test_deleting_keeps_the_historical_data` |
| **HU-2.3.6** | El visitante no ve los botones | **Interfaz** (pendiente) | — |
| | El servidor rechaza la llamada directa de un visitante | **Todos** los endpoints `/admin/*` responden 401 sin sesión; una cookie inventada también | `test_a_visitor_cannot_call_any_admin_action` (recorre todas las rutas) |
| | El administrador ve *Editar*, *Habilitar*…, *Eliminar*, *Sensores*, *Regenerar credenciales* | **Interfaz** (pendiente). *Sensores* y *Regenerar credenciales* son F2.4 y F2.5 | — |

**Escenarios de validación de la Feature:** el 3 (deshabilitar conserva los datos), el 4 (eliminar con confirmación) y el 5 (sin sesión no se accede) están cubiertos en el servidor. El 1 ("aparece en el mapa público") y el 2 ("el cambio se ve en el detalle público") **no se pueden comprobar hasta que el mapa y el detalle lean de esta base de datos** (F3.1 y F3.2); además el 1 y el 2 necesitan la interfaz.

## 4. Decisiones tomadas (revisar con el director)

| # | Decisión | Por qué |
|--:|----------|---------|
| 1 | Una estación nueva queda en **NoData**, no en *Active* | `RF-133` y `RN-15` (especificación v6). `HU-2.3.1` dice *Active*: **hay que corregir la historia** |
| 2 | **Ocultar una estación *Inactive* no está permitido** | V-07 solo ofrece *Habilitar* en ese estado; es `PA-37` (abierto). Cambiarlo es agregar un estado a una constante |
| 3 | Las alertas por acción **no llevan el nombre** del administrador, solo su identificador | Para que la anonimización de la cuenta no deje datos personales (`RN-20`, `RQ-52`) |
| 4 | Edición con **control de versión**: si otro administrador cambió la estación, se rechaza con 409 | `RQ-37`; el segundo no pisa al primero |
| 5 | Geocodificación con **Nominatim** (OpenStreetMap), 1 solicitud por segundo, `User-Agent` genérico | `PA-45` sigue abierto; es la opción gratuita documentada. **Si el PO elige otra, se cambia una clase** |
| 6 | El mapa y el detalle **públicos no se tocaron** | Siguen leyendo del prototipo (proveedores simulados). Conectarlos a la base y a los estados nuevos es F3.1 y F3.2 |
| 7 | Las acciones que cambian datos exigen el encabezado `X-Requested-With` | Protección contra solicitudes falsificadas desde otro sitio, además de `SameSite`. **El frontend debe enviarlo** |
| 8 | Zona esperada de las estaciones: latitud 5,9 a 6,4 y longitud −75,7 a −75,1 | `RQ-39`. **Es un supuesto mío** (el oriente antioqueño); ajustar con el investigador |
| 9 | Una estación debe tener **al menos un sensor** al crearse | `RQ-58`. Agregar y retirar sensores después es F2.4 |
| 10 | Sesión: 12 horas como máximo y 30 minutos de inactividad | `RQ-06`. Valores propuestos |

## 5. Lo que falta o no está validado

| Pendiente | Efecto | Quién |
|-----------|--------|-------|
| **Toda la interfaz** (login, formularios de crear y editar, ventanas de V-06, V-07, V-08, selección en el mapa, botones según rol) | Sin ella, F2.3 no se puede demostrar al PO | Estudiante 1 (Next.js), con los mockups de Estudiante 2 |
| **Integración con el bróker** (`LocalBrokerAdmin`): genera credenciales pero **no las instala**; no retira permisos | Las estaciones creadas **no pueden publicar** hasta que alguien cree su usuario en el bróker. La API lo indica con `broker_synced: false`. `SPK-02` y F2.5 | Estudiantes |
| **Sin límite de intentos de inicio de sesión** | Una cuenta se puede atacar por fuerza bruta (`RQ-05`). **Debe resolverse antes de publicar** | F3.4 |
| PostgreSQL con TimescaleDB no probado (todo se probó en SQLite) | Ver F2.2 | `SPK-03` |
| Estado *Hidden* y *Deleted* en el mapa y el listado públicos | Hoy no se aplica la visibilidad en la API pública (decisión 6) | F3.1, F3.2 |
| Restaurar una estación eliminada (`PA-28`), acceso a V-18 (`PA-44`), eliminar al último administrador (`PA-40`) | Fuera de F2.3; V-18 es *Could* | Director |
| El formato del mensaje por estación (RF-136) | La creación no pide un formato: todas usan el base. Llega con F2.5 | F2.5 |
| `HU-2.3.1` dice *Active* y la especificación v6 *NoData* | Corregir `historias_usuario.md` | Estudiantes |

## 6. Cómo probarlo

```powershell
cd backend
python -m pytest                                  # 279 pruebas, sin bróker ni PostgreSQL

# Servidor real contra SQLite (desarrollo)
$env:DATABASE_URL = "sqlite:///C:/ruta/desarrollo.db"
$env:SESSION_COOKIE_SECURE = "false"              # solo con http en local
alembic upgrade head
python -m app.auth.create_admin --name "Ana Pérez" --email admin@ejemplo.org
uvicorn app.main:app --port 8000
```

La documentación interactiva de la API queda en `http://localhost:8000/docs`.
