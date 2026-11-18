# F2.7 Estaciones eliminadas: qué se hizo y qué falta

**Feature:** F2.7 (`HU-2.7.1`), prioridad *Could*. **Fecha:** 2026-11-18.
**Estado:** el **servidor** está implementado y probado (12 pruebas nuevas; 598 en el backend) y se verificó en la aplicación local. **La interfaz (V-18) no existe.**
**Código:** `SqlStationRepository.list_deleted`, `StationAdminService.list_deleted` y `GET /admin/stations/deleted` en `backend/app/api/v1/admin_stations.py`.

## 1. Endpoint

| Método y ruta | Qué hace |
|---------------|----------|
| `GET /api/v1/admin/stations/deleted` | Estaciones *Deleted*, de la eliminada más recientemente a la más antigua. Cada una trae nombre, ID (`code`), dirección, fecha, administrador que la eliminó y motivo. Solo administradores |

## 2. Criterios de aceptación

| Criterio | Cómo se cumple | Prueba principal |
|----------|----------------|------------------|
| El botón *Estaciones eliminadas* del listado abre la vista | **Interfaz** (pendiente). El servidor ya entrega los datos | — |
| Cada tarjeta muestra nombre, ID, dirección, fecha, administrador y motivo | Los seis datos vienen en la respuesta | `test_each_deleted_station_shows_name_id_address_date_administrator_and_reason`, `test_http_lists_deleted_stations_with_traceability` |
| Sin estaciones eliminadas, se muestra el mensaje | La respuesta es una lista vacía; el mensaje es de la interfaz | `test_http_empty_list` |
| Un visitante no puede abrir la vista | Responde 401 sin sesión | `test_a_visitor_cannot_open_the_deleted_stations_view` |

**Escenario de validación:** "un administrador abre la lista y ve quién las eliminó, cuándo y por qué" está cubierto en el servidor.

## 3. Decisiones

| # | Decisión | Por qué |
|--:|----------|---------|
| 1 | El nombre del administrador es **nulo** si su cuenta se anonimizó; se conserva su identificador | `RN-20`, `PA-40`: la vista debe mostrar "Usuario no disponible" |
| 2 | Las estaciones **ocultas** no aparecen aquí (siguen en el listado normal) | Solo las *Deleted* son "eliminadas" (`RN-04`) |
| 3 | La ruta fija `/stations/deleted` se declara **antes** de `/stations/{id}` | Para que `deleted` no se interprete como un identificador |

## 4. Lo que falta

| Pendiente | Efecto | Quién |
|-----------|--------|-------|
| **Interfaz de V-18** y el botón en el listado (V-03) | Sin ella no se puede demostrar al PO | Estudiante 1, con los mockups |
| **Restaurar una estación eliminada** (`PA-28`) | **No existe**: eliminar es definitivo desde la plataforma. Los datos se conservan en la base, pero no hay forma de recuperar la estación | Director |
| **Acceso a la vista** (`PA-44`) | Propuesta por defecto: un botón en el listado. Falta confirmarla | Director |
| Las estaciones eliminadas no ocupan el código de otra | El código de una eliminada **sigue ocupado** (no se reutiliza); al crear otra se asigna el siguiente | — |

## 5. Estado de la Épica 2 (Integración y gestión de datos)

| Feature | Servidor | Interfaz | Validación con infraestructura real |
|---------|:--------:|:--------:|-------------------------------------|
| F2.1 Contrato MQTT y simulador | ✔ | No aplica | Contrato **sin aceptar por Electrónica** |
| F2.2 Recepción y validación de lecturas | ✔ | No aplica | PostgreSQL con TimescaleDB **sin probar** (`SPK-03`) |
| F2.3 Administración de estaciones | ✔ | ✘ | Bróker real sin probar |
| F2.4 Catálogo y asignación de sensores | ✔ | ✘ | — |
| F2.5 Credenciales y formatos | ✔ | ✘ | Mosquitto real **sin probar** (`SPK-02`) |
| F2.6 Estados y alertas | ✔ (sin anomalías) | ✘ | — |
| F2.7 Estaciones eliminadas | ✔ | ✘ | — |

Pruebas del backend: **598**; del simulador: **78**. Lo que sigue pendiente de decisiones externas está en los documentos de cada Feature (`PA-24`, `PA-28`, `PA-33`, `PA-37`, `PA-44`, `PA-45`, `PA-46`, `PA-48`, `PA-50`, `PA-52`, `PA-54`, `PA-56`).
