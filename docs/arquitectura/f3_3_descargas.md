# F3.3 Descarga de datos (CSV y JSON)

**Fecha:** 2026-11-19. **Estado:** servidor y pantalla implementados; 35 pruebas nuevas (717 en el backend), y el ciclo completo se verificó contra la aplicación local con el hilo real de generación. La pantalla no se vio en un navegador. Migración `0008`.

## Qué hay

| Historia | Pantalla | Servidor (público, sin sesión) |
|----------|----------|--------------------------------|
| HU-3.3.1 Generar (V-05) | `/downloads`; el botón *Generar archivo de descarga* de las tablas la abre con los filtros precargados | `POST /public/downloads`, `GET /public/downloads/config` |
| HU-3.3.2 Seguimiento, cancelación y descarga | Panel con estado, avance, *Cancelar* y *Descargar* | `GET /public/downloads/{id}`, `POST …/cancel`, `GET …/file` |
| HU-3.3.3 Temporales y límites | — | Retención de 12 h, último archivo por persona, límites por IP |

## Comportamiento

- **Contenido.** Una fila por lectura: fecha y hora en UTC y en hora de Colombia, estación, sensor, variable, unidad, valor y si la hora fue corregida. **Incluye la cita** del macroproyecto: en el CSV, líneas que empiezan con `#` antes del encabezado; en el JSON, el campo `cita` al inicio con los filtros usados. CSV en UTF-8 **sin** BOM (si Excel muestra mal las tildes, abrirlo con *Datos → Desde texto*, codificación UTF-8).
- **Fechas.** Son días de Colombia con ambos extremos incluidos.
- **Estaciones ocultas y eliminadas** nunca se exportan, ni se pueden pedir por nombre (`RN-39`).
- **Validación antes de iniciar:** formato, fechas completas y en orden, rango máximo, códigos que existan, captcha, límite de uso, que haya datos y que no pasen del máximo de registros. Si algo falla no se crea ninguna tarea.
- **Estados:** Validando, Generando, Generado, Error y Cancelado, con avance en porcentaje. *Cancelar* solo en Validando o Generando (el servidor lo rechaza en otros estados); *Descargar* solo en Generado.
- **Cancelar** detiene la escritura, borra el archivo a medias y permite generar otro. Una persona solo puede tener **una generación activa**.
- **Retención.** Cada archivo se elimina a las **12 horas** (limpieza cada 10 minutos y también al consultar), y al generar uno nuevo se elimina el anterior de esa persona. Sin historial. Un archivo vencido responde 410.
- **Escala.** El archivo se escribe por lotes de 5.000 filas con paginación por llave, sin cargar todo en memoria.
- Si el servidor se reinicia mientras genera, la tarea queda en *Error* y se invita a generar de nuevo.

## Límites y decisiones por defecto (`PA-46`, a confirmar)

| Concepto | Valor propuesto | Ajuste |
|----------|-----------------|--------|
| Rango máximo | 730 días | `DOWNLOADS_MAX_RANGE_DAYS` |
| Registros máximos por archivo | 1.000.000 | `DOWNLOADS_MAX_ROWS` |
| Archivos por IP y hora | 5 (cuentan también los intentos rechazados por demasiados registros: cada uno consulta la base) | `DOWNLOADS_MAX_REQUESTS_PER_HOUR` |
| Descargas por IP y hora | 20 | `DOWNLOADS_MAX_DOWNLOADS_PER_HOUR` |
| Retención | 12 h | `DOWNLOADS_RETENTION_HOURS` |
| Identificar a la persona | **Por IP** (solo se guarda el hash). Quien sabe el identificador de su generación puede descargarla aunque cambie de IP | — |

## Lo que falta o es provisional

| Pendiente | Efecto |
|-----------|--------|
| **Texto de la cita y licencia (`PC-14`)** | El archivo lleva un texto provisional marcado "por definir". **No publicar sin el texto del área legal** |
| **Proveedor de captcha (`PA-46`)** | Por defecto **desactivado** (`CAPTCHA_BACKEND=none`). Con `turnstile` (Cloudflare) el servidor lo verifica y la pantalla lo muestra, pero **no se probó contra el servicio real** |
| Detrás de un proxy la IP sería la del proxy | Igual que el límite de inicio de sesión; configurar al desplegar |
| La generación corre en un hilo del servidor, no en un *worker* aparte | El ADR-0010 prevé una cola sobre PostgreSQL con *worker* (a validar en `SPK-05`). El estado persiste en la base y el generador está separado del lanzador, así que pasarlo a un *worker* no cambia su lógica |
| Un archivo de millones de filas con PostgreSQL | No se probó el rendimiento con TimescaleDB (`SPK-03`) |
| Sin pruebas automáticas de la pantalla | No hay |
