# F3.1 y F3.2 Consulta pública: qué se hizo y qué falta

**Fecha:** 2026-11-18. **Estado:** servidor probado (29 pruebas nuevas; 627 en el backend). La web compila y responde, pero **no se vio en un navegador** (no había uno disponible en la sesión): falta una revisión visual.

## 1. API pública (sin sesión, solo lectura): `/api/v1/public`

| Ruta | Uso |
|------|-----|
| `GET /stations` | Mapa y listado: estaciones visibles con estado, nivel de alerta, sensores y variables en alerta |
| `GET /stations/{code}` | Detalle con el último valor de cada variable. Oculta o eliminada: 404 |
| `GET /catalog` | Sensores y sus variables, para los filtros |
| `GET /series?sensor&variable&station*&range` | Gráfico: promedio, mínimo, máximo y conteo por intervalo |
| `GET /readings?limit&station&sensor&variable` | Tabla de últimos registros (10, 20, 50 o 100) |
| `GET /config/refresh` | Intervalo de actualización (ya existía, V-15) |

**Regla de visibilidad:** todo pasa por `SqlPublicRepository`, que excluye *Hidden* y *Deleted* en mapa, listado, detalle, series y tablas. Pedir una estación oculta por nombre devuelve vacío o 404.

**Rangos (sección 2.7):** 24h (intervalos de 10 min), 7d (1 h), 30d (6 h), 1y y 2y (1 día): máximo ~730 puntos por serie. Los periodos sin lecturas no generan puntos; la web corta la línea (no interpola).

## 2. Web (Next.js)

- **Mapa** (`/`): Leaflet, un marcador por estación; gris y opaco si no hay datos o está desconectada, si no el color del nivel más alto; texto del nivel, leyenda y aviso de datos indicativos. Mouse: resumen al pasar y clic abre el detalle. Táctil: ventana con enlace al detalle.
- **Listado** (`/stations`): tarjetas, gráfico comparativo por estaciones, tabla con filtros.
- **Detalle** (`/stations/{code}`): tarjetas por sensor con último valor y unidad, gráfico (modo una variable o comparación de sensores con la misma variable) y tabla.
- Se actualiza solo con el intervalo configurado; si falla, conserva lo último y avisa que puede estar desactualizado. Fechas en hora de Colombia.
- Se quitó del prototipo el administrador y las notificaciones de ejemplo, y el enlace a *Alertas* (es de administración; su pantalla sigue con datos simulados).

## 3. Pendiente

| Pendiente | Nota |
|-----------|------|
| Revisión visual en navegador y en celular | No hecha |
| Botón *Generar archivo de descarga* (V-05) | Hecho: ver `f3_3_descargas.md` |
| Correo de contacto del pie (`PA-43`) | Variable `NEXT_PUBLIC_CONTACT_EMAIL`; hoy dice "por definir" |
| Color por última lectura o promedio (`PC-22`, `PA-24`) | Se usa el nivel de alerta ya calculado en F2.6 |
| Agregación en PostgreSQL | La rama de `postgresql` en `_bucket` no se ha probado (`SPK-03`); usar agregados continuos de TimescaleDB para 1y y 2y |
| Teselas de OpenStreetMap | Aceptables en desarrollo; para producción definir proveedor según su política de uso |
| `npm audit` reporta 6 vulnerabilidades en dependencias | No revisadas |
| Rutas antiguas `/stations`, `/alerts`, `/dashboard` de la API | Siguen con datos simulados; retirarlas cuando nada las use |
