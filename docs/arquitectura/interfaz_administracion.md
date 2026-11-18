# Interfaz de administración (primera parte)

**Fecha:** 2026-11-18. **Estado:** compila y las páginas responden; **sin revisión visual ni pruebas automáticas de interfaz**. Es **provisional**: se hizo sin los mockups (los entrega el compañero) y debe ajustarse a ellos.

## Qué hay

| Ruta | Vista | Servidor que usa |
|------|-------|------------------|
| `/login` | Inicio de sesión (V-01) | `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` |
| `/admin/stations` | Gestión de estaciones: editar, deshabilitar (con opción de ocultar), habilitar, mostrar, eliminar con motivo y contraseña (V-07, V-08) | `/admin/stations*` |
| `/admin/stations/new` | Crear estación (V-14): búsqueda de dirección, sensores, y credenciales mostradas **una sola vez** (C-12) | `POST /admin/stations`, `/admin/geocode` |
| `/admin/stations/{id}` | Editar nombre, descripción, dirección y coordenadas (V-06), con control de edición simultánea | `PATCH /admin/stations/{id}` |
| `/admin/stations/deleted` | Estaciones eliminadas (V-18) | `GET /admin/stations/deleted` |
| `/admin/alerts` | Lista de alertas con filtros, marcar vista o no vista, contador en la barra lateral (V-16) | `/admin/alerts*` |
| `/admin/alerts/{id}` | Detalle con evidencia; abrirlo la marca como vista (V-17) | `GET /admin/alerts/{id}` |

La sesión usa la cookie `HttpOnly` del servidor; las vistas `/admin/*` redirigen a `/login` sin sesión, y el servidor la exige de todos modos. Las acciones que cambian datos envían `X-Requested-With`. Se verificó que la verificación previa de CORS acepta `PATCH`, `PUT` y ese encabezado.

Se retiró la pantalla pública *Alertas* del prototipo (datos simulados).

### Segunda parte (misma fecha)

| Ruta o acción | Vista | Servidor |
|---------------|-------|----------|
| `/admin/config` | Configuración (V-15): parámetros del sistema, umbrales globales y excepciones por estación | `/admin/settings`, `/admin/thresholds`, `/admin/stations/{id}/thresholds` |
| `/admin/sensors` | Catálogo de sensores (V-25): crear, editar variables y rangos físicos, activar o desactivar, eliminar (un sensor con historial solo se desactiva) | `/admin/sensors*` |
| Editar una estación → *Sensores de la estación* | Agregar y retirar sensores de una estación ya creada (V-26); las lecturas se conservan | `/admin/stations/{id}/sensors` |
| `/admin/formats` | Formatos MQTT (V-27): crear, editar como versión nueva, probar con un mensaje de ejemplo (no guarda lecturas), historial y restaurar, y asignar formato a cada estación | `/admin/formats*`, `/admin/stations/{id}/format` |
| Gestión de estaciones → *Credenciales* | Regenerar credenciales (V-28), con contraseña; se muestran una sola vez | `/admin/stations/{id}/credentials/regenerate` |

## Qué falta

| Pendiente | Nota |
|-----------|------|
| Ajustar a los mockups | Textos, orden, componentes |
| Listado, edición y eliminación de otros administradores (V-33 a V-35) | Perfil, contraseña, recuperación, registro y eliminación de cuenta ya están: ver `f3_4_f3_5_cuentas.md` |
| Analítica (calibración, estimación) | No iniciada. La descarga de archivos (V-05) ya está: ver `f3_3_descargas.md` |
| Eliminar un formato MQTT | No hay endpoint: solo se puede dejar de usar |
| Pruebas automáticas de interfaz | No hay |
| Limitar intentos de inicio de sesión (`RQ-05`) | **Hecho**: ver `limite_intentos_login.md`. Falta configurar el proxy al desplegar |
