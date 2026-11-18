# ADR-0012: Mapas con Leaflet y OpenStreetMap; geocodificación con Nominatim

- Estado: Propuesta (`SPK-07` no se ejecutó como spike formal; la decisión se tomó al implementar)
- Fecha: 2026-11-19
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `R-01`, `PA-45`, `RNF-09`, V-02, V-04, V-14, V-06, `SPK-07`, `ADR-0005`

## Contexto

- La plataforma muestra un mapa público con una estación por marcador (V-02) y, para administradores, convierte una dirección en coordenadas y al revés al crear o editar una estación (V-14, V-06).
- El presupuesto es de $2.000.000 a 24 meses (`R-01`): los servicios de mapas de pago, con clave de API y cobro por consulta, son un riesgo.
- El mapa es de uso público y sin sesión, así que el costo no puede crecer con las visitas.

## Opciones consideradas

| Opción | Costo | Resumen |
|--------|-------|---------|
| **A. Leaflet + teselas de OpenStreetMap + Nominatim** | $0 | Gratuito; las teselas y Nominatim tienen **políticas de uso** (atribución, límites, identificarse) |
| B. MapLibre + teselas vectoriales de un proveedor | Capa gratuita limitada | Mejor aspecto y rendimiento; exige cuenta y clave, y su capa gratuita puede cambiar |
| C. Google Maps | Cobro por consulta | Mejor calidad de geocodificación; clave de API y costo que crece con las visitas |
| D. Ingreso manual de coordenadas, sin mapa de fondo | $0 | Descartada para el mapa público: no cumple V-02 |

## Decisión

**Opción A.** Leaflet 1.9 (usado directamente, sin `react-leaflet`, y cargado solo en el navegador) con teselas de OpenStreetMap y atribución visible. La geocodificación (dirección ↔ coordenadas) usa **Nominatim** y se hace **en el servidor**, solo para administradores, con:

- un `User-Agent` genérico, sin datos de personas ni del proyecto;
- **máximo 1 solicitud por segundo**, respetado por el propio cliente (`NominatimGeocoder`);
- una zona esperada de estaciones (rectángulo configurable) para rechazar coordenadas fuera de Rionegro.

## Justificación y fuentes

1. **Costo (`R-01`):** $0 y sin clave de API, y no crece con las visitas al mapa.
2. **Uso administrativo de Nominatim:** crear o editar estaciones es esporádico, muy por debajo de 1 solicitud por segundo.
3. **Portabilidad:** Leaflet permite cambiar el proveedor de teselas cambiando una dirección (`documento_fundacional.md` §8.4).

## Consecuencias

**Positivas:** sin costo ni cuentas; el geocodificador se puede reemplazar (existe una interfaz y las pruebas usan uno falso); si Nominatim falla, se puede escribir la latitud y la longitud a mano.

**Negativas / pendientes**
- **Las teselas públicas de OpenStreetMap no son para producción con tráfico:** su política de uso lo limita. Antes de publicar hay que **elegir un proveedor de teselas** (uno con capa gratuita o autoalojado) o confirmar que el volumen es bajo (`PA-45`).
- Nominatim es un servicio compartido sin garantías de disponibilidad.
- La ubicación por clic en el mapa (HU-2.3.2) todavía no está hecha.

## Aceptación

Pendiente de registrar en el acta del Release.
