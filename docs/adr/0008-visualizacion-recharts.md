# ADR-0008: Visualización de datos con Recharts en el frontend

- Estado: Propuesta (validar en `SPK-04`). **Cambia la candidata Apache ECharts del documento fundacional original** (`ADR-008`, abierta).
- Fecha: 2026-11-18
- Decisores: Estudiante 1 y Estudiante 2; avala el Director (Product Owner)
- Relacionado con: `ADR-0005`, `ADR-0006`, `RNF-01`, `RNF-04`, `RNF-12`, `RQ-18`

## Contexto

- Las vistas V-03 y V-04 necesitan gráficos interactivos con filtros, comparación entre sensores y rangos de hasta 2 años, adaptables a celular y con lenguaje claro.
- El prototipo ya usa **Recharts 3.10** (SVG) en varios gráficos.
- El diseño de datos limita cada serie a ≈ 1.500 puntos mediante agregados (`modelo_datos.md` §6.2).

## Opciones consideradas

| Opción | A favor | En contra |
|--------|---------|-----------|
| **A. Recharts** (ya en el prototipo) | Componentes React declarativos; ya integrado | SVG: se degrada con decenas de miles de puntos |
| **B. Apache ECharts** (candidata original) | Canvas; muy buen rendimiento con muchos puntos; submuestreo | Hay que reescribir los gráficos existentes |
| **C. Grafana** | Muy completo | Interfaz técnica, incrustación con *iframe*, un servicio más (memoria) |
| **D. Matplotlib** | Útil para figuras de la tesis | Imágenes estáticas en el servidor; poca interactividad |

## Decisión

Usar **Recharts** para las vistas públicas y de analítica, **siempre a través de componentes propios** (`components/charts`), de modo que una eventual migración toque un solo lugar. La API **entrega series ya agregadas** según el rango (≈ 1.500 puntos o menos por serie), lo que hace adecuado un gráfico SVG. Matplotlib queda para las figuras de la tesis y los notebooks de calibración; Grafana, solo como opción de monitoreo interno si sobra capacidad.

**Criterio de cambio:** si `SPK-04` muestra que el gráfico de 2 años o la comparación de sensores con varias series se vuelve lento en un celular de gama media, se migra a ECharts detrás del mismo componente.

## Justificación y fuentes

1. **Reutilización:** los gráficos existentes ya funcionan; reescribirlos consume capacidad del cronograma (`cronograma_proyecto.md` §4).
2. **Volumen de puntos:** con agregados continuos, el rendimiento depende del número de puntos que llegan al navegador, no del volumen almacenado (`modelo_datos.md` §6.2).
3. **Comparación de `documento_fundacional.md` §8.2:** una librería en el frontend supera a Matplotlib y a Grafana para las vistas públicas en interactividad, integración, lenguaje claro y adaptabilidad.

## Consecuencias

**Positivas:** sin reescritura; sin servicios adicionales.

**Negativas / pendientes**
- Recharts puede quedarse corto si crece el número de series o puntos; hay una salida definida.
- Hay que consolidar `components/charts` (hoy hay varios componentes parecidos).
- Verificar la accesibilidad (`RNF-02`): el nivel o estado no debe depender solo del color.

## Actualización 2026-12-27: se migra a Apache ECharts

Según `migracion-recharts-a-echarts.md` (decisión `D-77` y `ADR-008` del repositorio de documentación,
2026-12-21), la librería definitiva es **Apache ECharts**; esta decisión de Recharts queda **reemplazada**.
El frontend se migró a **ECharts 6.1.0**, usado solo desde `components/charts` (`EChart.tsx` es el
envoltorio; el estilo está en `theme.ts` y `echarts-setup.ts`). Se conservan las reglas: la librería no
se importa en páginas ni en `features/`, los huecos sin datos no se interpolan (`RN-34`) y el color no
es la única señal (`RNF-02`).

## Aceptación

Pendiente de registrar en el acta del Release.
