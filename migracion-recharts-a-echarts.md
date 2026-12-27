# Prompt: migrar los gráficos del frontend de Recharts a Apache ECharts

Decisión: `ADR-008` (*Aceptada*, `D-77`, 2026-12-21). Copiar el bloque siguiente en una sesión de Claude Code abierta en la raíz del repositorio de código (`IoT-Monitoring-System-UCO/`). Rama sugerida: `feature/AB123-migrar-graficas-echarts` desde `develop` (`AB123` es el elemento de Azure Boards; si no existe, preguntar antes de crear la rama).

Se puede delegar al subagente `frontend`; el contrato ya está definido abajo.

---

```text
Objetivo
Reemplazar Recharts por Apache ECharts en el frontend (Next.js 16 + React 19 + TypeScript estricto + Tailwind 3), sin cambiar lo que ve el usuario más allá de la mejora de rendimiento. Decisión registrada en ADR-008 (documentos/Trabajo_Grado_Documentacion/02-arquitectura/adr/adr-008-libreria-de-graficas.md): ECharts es la librería definitiva y solo se usa a través de components/charts.

Contexto verificado
- frontend/package.json tiene "recharts": "3.10.0". No hay echarts instalado.
- Recharts se importa en cuatro archivos:
  1. frontend/src/components/charts/TimeSeriesChart.tsx — LineChart de Measurement[] (temperature, etc.), prop `compact`, etiquetas con Intl.DateTimeFormat("es-CO").
  2. frontend/src/components/charts/AirQualityBarChart.tsx — BarChart con series pm25 y pm10.
  3. frontend/src/features/stations/components/HistoryChart.tsx (323 líneas) — LineChart multiserie con rangos 24h/7d/30d/1y/2y, zona horaria America/Bogota, paleta COLORS, `connectNulls={false}` (los huecos "sin datos" NO se interpolan, RN-34), usado por StationDetailClient.tsx y StationsClient.tsx.
  4. frontend/src/features/calibration/ScatterPanel.tsx — ScatterChart "Crudo" vs calibrado con ReferenceLine; usado por ModelCard.tsx.
- Existen reexportaciones: components/charts/air-quality-chart.tsx y environment-chart.tsx. Mantenerlas funcionando.
- Regla del proyecto: la librería de gráficas nunca se importa en páginas ni en features/; solo dentro de components/charts. Hoy HistoryChart y ScatterPanel la importan directamente: la migración debe corregirlo.

Qué hacer
1. Antes de escribir código, lee frontend/AGENTS.md, docs/ai/stack.md y la guía de Next.js de la versión instalada (node_modules/next/dist/docs/, si existe). Consulta el lockfile y la documentación de la versión de echarts que instales; no uses APIs de memoria.
2. Instala `echarts` (última versión estable; di cuál). Decide, y explica en una línea, si usas `echarts-for-react` o un envoltorio propio con useRef/useEffect/ResizeObserver. Recomendado: envoltorio propio (menos dependencias); si eliges echarts-for-react, di qué resuelve y por qué lo preferiste. No agregues otras dependencias.
3. Crea en components/charts un envoltorio base (por ejemplo `EChart.tsx`, "use client"):
   - Importa por módulos: `echarts/core` + solo LineChart, BarChart, ScatterChart, GridComponent, TooltipComponent, LegendComponent, DataZoomComponent, MarkLineComponent, DatasetComponent, CanvasRenderer, y `LabelLayout`/`UniversalTransition` solo si hacen falta. Nada de `import * as echarts from "echarts"`.
   - Recibe `option`, `height`, `loading`, `onReady` opcional; redimensiona con ResizeObserver; hace dispose al desmontar; sin SSR (carga diferida con next/dynamic y ssr:false donde haga falta).
   - Define un tema único (colores de la paleta COLORS, tipografía, ejes #70817c, rejilla #e8efec, tooltip con borde redondeado) para que el estilo esté en un solo lugar.
   - Accesibilidad (RNF-02): `aria-label` y un resumen en texto del gráfico; el color nunca es la única señal (usar nombre de serie en la leyenda y el tooltip).
4. Migra los cuatro archivos al envoltorio, conservando sus props y su comportamiento:
   - Series de tiempo en eje `type: "time"` con zona horaria America/Bogota y formato es-CO; los huecos como `null` con `connectNulls: false` (no interpolar).
   - Series largas (24h–2y, datos cada 30 s o agregados): `sampling: "lttb"`, `showSymbol: false`, `large`/`progressive` si aplica, y `dataZoom` (inside + slider) para zoom.
   - Tooltip con eje compartido (cursor) que muestre el valor de cada serie con su unidad.
   - Leyenda y colores iguales a los actuales; los 8 colores de COLORS.
   - ScatterPanel: dos series de dispersión y la línea de referencia con `markLine`.
   - AirQualityBarChart: dos series de barras con esquinas redondeadas.
   - Mueve la construcción de `option` de HistoryChart y ScatterPanel a components/charts (por ejemplo `TimeSeriesMultiChart`, `ScatterComparisonChart`); en features/ solo quedan datos, filtros y estados de carga/vacío/error.
5. Quita `recharts` de package.json y del lockfile (npm uninstall recharts). Comprueba con grep que no quede ningún import de "recharts" en el repositorio.
6. No toques el backend, los contratos ni los textos de la interfaz. No crees commits ni hagas push (los commits los crea el usuario con /commit).

Criterio de terminado (ejecuta y reporta la salida real)
- Desde frontend/: `npm run lint`, `npm run typecheck`, `npm run format:check`, `npm run build` sin errores.
- `grep -rn "recharts" frontend/src frontend/package.json` sin resultados; `grep -rn "from \"echarts" frontend/src` solo dentro de components/charts.
- Verificación visual con `npm run dev` (levanta el backend o los datos simulados si hace falta): detalle de estación y listado con 2 series comparadas, rangos 24h/7d/30d/1y/2y, zoom y cursor, un hueco sin datos sin interpolar, dispersión de calibración, barras de calidad del aire; en un ancho de celular (~375 px) y en escritorio. Si no puedes abrir el navegador, dilo explícitamente en lugar de afirmar que se verificó.
- Tamaño del paquete: compara el First Load JS de las rutas con gráficos antes y después (`npm run build`) y repórtalo.
- Las pruebas de frontend no están configuradas (deuda): no declares "probado" lo que solo pasó lint/typecheck/build; di qué verificaste y qué no.

Al terminar
- Lista los archivos modificados, la versión de echarts instalada y cualquier diferencia visual respecto a Recharts.
- Actualiza docs/ai/stack.md con la versión de ECharts y la fecha de verificación.
- Propón (sin ejecutar) el mensaje de commit.
```

---

**Después de migrar (en este repositorio de documentación):** registrar el resultado en `GC-017` (tamaño del paquete y fecha), y si el director avala la decisión, anotar el aval en el acta del Release.
