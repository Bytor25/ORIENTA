"use client";

import { useMemo } from "react";
import { EChart } from "@/components/charts/EChart";
import {
  asList,
  escapeHtml,
  formatNumber,
  formatWallClock,
  TIME_FORMATS,
  toWallClock,
  withUnit,
  type TimeGranularity,
  type TooltipParam,
} from "@/components/charts/format";
import { AXIS_TEXT, seriesColor } from "@/components/charts/theme";

export interface TimePoint {
  /** Instante en milisegundos (Date.getTime()). */
  time: number;
  /** `null` = sin dato: la línea se corta, nunca se interpola (RN-34). */
  value: number | null;
}

export interface TimeSeries {
  id: string;
  name: string;
  unit?: string | null;
  /** Sin color, usa la paleta según la posición de la serie. */
  color?: string;
  /** Separación normal entre puntos. Si entre dos hay más de 1,5 veces, se deja un hueco. */
  intervalMs?: number;
  points: TimePoint[];
  smooth?: boolean;
}

interface Props {
  series: TimeSeries[];
  granularity: TimeGranularity;
  /** Unidad que se escribe junto a los números del eje vertical. */
  yUnit?: string | null;
  /** Zoom con rueda (con Ctrl), pellizco y barra inferior. */
  zoom?: boolean;
  height?: number | string;
  ariaLabel: string;
}

/** Con pocos puntos se dibujan los marcadores: un punto aislado no forma línea. */
const MARKERS_UP_TO = 80;

function toData(series: TimeSeries): Datum[] {
  const data: Datum[] = [];
  const step = series.intervalMs;
  let previous: number | undefined;
  for (const point of series.points) {
    // Si falta más de un intervalo se inserta un vacío para que la línea se corte.
    if (step && previous !== undefined && point.time - previous > step * 1.5) {
      data.push([toWallClock(previous + step), null]);
    }
    data.push([toWallClock(point.time), point.value]);
    previous = point.time;
  }
  return data;
}

type Datum = [number, number | null];

/** Índice del punto más cercano a `x` en una serie ordenada por tiempo. */
function nearestIndex(data: Datum[], x: number): number {
  let low = 0;
  let high = data.length - 1;
  while (low < high) {
    const mid = (low + high) >> 1;
    if (data[mid][0] < x) low = mid + 1;
    else high = mid;
  }
  return low > 0 && x - data[low - 1][0] <= data[low][0] - x ? low - 1 : low;
}

function summarize(series: TimeSeries[], yUnit?: string | null): string {
  const parts = series.map((item) => {
    const values = item.points.flatMap((p) => (p.value === null ? [] : [p.value]));
    if (!values.length) return `${item.name}: sin datos.`;
    const unit = item.unit ?? yUnit;
    const last = values[values.length - 1];
    return (
      `${item.name}: ${values.length} valores, mínimo ${withUnit(formatNumber(Math.min(...values)), unit)}, ` +
      `máximo ${withUnit(formatNumber(Math.max(...values)), unit)}, último ${withUnit(formatNumber(last), unit)}.`
    );
  });
  return (
    `Gráfico de líneas con ${series.length} ${series.length === 1 ? "serie" : "series"}. ` +
    `${parts.join(" ")} Los periodos sin datos se muestran como huecos en la línea.`
  );
}

/**
 * Series de tiempo (una o varias líneas). Los huecos sin datos quedan en blanco, no se unen. Las
 * series largas se reducen con LTTB (que conserva los vacíos) y se pueden acercar con el zoom.
 */
export function TimeSeriesMultiChart({
  series,
  granularity,
  yUnit,
  zoom = true,
  height,
  ariaLabel,
}: Props) {
  const option = useMemo(() => {
    const formats = TIME_FORMATS[granularity];
    const prepared = series.map((item, index) => ({
      item,
      data: toData(item),
      color: seriesColor(index, item.color),
    }));
    return {
      useUTC: true, // las fechas ya vienen en hora de Bogotá (ver toWallClock)
      animation: false,
      color: prepared.map((entry) => entry.color),
      grid: { top: 16, right: 16, left: 76, bottom: zoom ? 88 : 48 },
      legend: { type: "scroll", bottom: 0 },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "line", lineStyle: { color: AXIS_TEXT, type: "dashed" } },
        // ECharts solo informa de la serie con el punto más cercano al cursor, y el submuestreo hace
        // que cada serie conserve puntos distintos. Por eso cada valor se busca aquí, en los datos completos.
        formatter: (params: TooltipParam | TooltipParam[]) => {
          const first = asList(params)[0]?.value;
          if (!Array.isArray(first)) return "";
          const x = first[0] as number;
          const rows = prepared.map(({ item, data, color }) => {
            const found = data.length ? data[nearestIndex(data, x)] : undefined;
            const reach = item.intervalMs ? item.intervalMs * 1.5 : Infinity;
            const value = found && Math.abs(found[0] - x) <= reach ? found[1] : null;
            const text =
              value === null
                ? "sin datos"
                : `<b>${withUnit(formatNumber(value), item.unit ?? yUnit)}</b>`;
            const marker = `<span style="display:inline-block;margin-right:4px;border-radius:10px;width:10px;height:10px;background-color:${color}"></span>`;
            return `${marker} ${escapeHtml(item.name)}: ${text}`;
          });
          return `${escapeHtml(formatWallClock(x, formats.tooltip))}<br/>${rows.join("<br/>")}`;
        },
      },
      xAxis: {
        type: "time",
        min: "dataMin",
        max: "dataMax",
        axisLabel: {
          hideOverlap: true,
          formatter: (value: number) => formatWallClock(value, formats.axis),
        },
      },
      yAxis: {
        type: "value",
        axisLabel: { formatter: (value: number) => withUnit(formatNumber(value), yUnit) },
      },
      dataZoom: zoom
        ? [
            { type: "inside", zoomOnMouseWheel: "ctrl", filterMode: "none" },
            { type: "slider", height: 18, bottom: 30, filterMode: "none", brushSelect: false },
          ]
        : [],
      series: prepared.map(({ item, data }) => ({
        id: item.id,
        name: item.name,
        type: "line",
        data,
        smooth: item.smooth ?? false,
        connectNulls: false, // los huecos "sin datos" no se interpolan (RN-34)
        sampling: "lttb",
        showSymbol: item.points.length <= MARKERS_UP_TO,
        symbolSize: 6,
        lineStyle: { width: 2.2 },
      })),
    };
  }, [series, granularity, yUnit, zoom]);

  return (
    <EChart
      option={option}
      height={height}
      ariaLabel={ariaLabel}
      summary={summarize(series, yUnit)}
    />
  );
}
