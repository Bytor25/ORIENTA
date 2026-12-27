"use client";

import { useMemo } from "react";
import { EChart } from "@/components/charts/EChart";
import { asList, escapeHtml, type TooltipParam } from "@/components/charts/format";
import { AXIS_TEXT } from "@/components/charts/theme";

interface Props {
  /** Cada punto: [referencia, sensor crudo, sensor calibrado]. */
  points: [number, number, number][];
  unit: string;
  variable: string;
}

const DIAGONAL = "#64748b";

/**
 * Crudo y calibrado frente a la referencia, con la diagonal g(x) = x. La referencia va en el eje x y los
 * dos ejes comparten rango, para que la diagonal se vea a 45° y la comparación sea honesta.
 */
export function ScatterComparisonChart({ points, unit, variable }: Props) {
  const { option, summary } = useMemo(() => {
    const raw = points.map(([ref, rawValue]) => [ref, rawValue]);
    const calibrated = points.map(([ref, , cal]) => [ref, cal]);
    const all = points.flatMap(([ref, r, c]) => [ref, r, c]);
    const low = Math.min(...all);
    const high = Math.max(...all);
    const pad = (high - low) * 0.05 || 1;
    const min = Math.floor(low - pad);
    const max = Math.ceil(high + pad);
    const axis = `${variable} (${unit})`;
    const axisStyle = {
      type: "value",
      min,
      max,
      axisLine: { show: true, lineStyle: { color: AXIS_TEXT } },
      axisTick: { show: true },
    };
    return {
      summary:
        `Gráfico de dispersión con ${points.length} puntos: el valor del sensor, crudo y calibrado, ` +
        `frente a la referencia, en ${axis}. La línea punteada marca la coincidencia exacta.`,
      option: {
        animation: false,
        grid: { top: 40, right: 20, left: 60, bottom: 52 },
        legend: { top: 0 },
        tooltip: {
          trigger: "item",
          formatter: (param: TooltipParam | TooltipParam[]) => {
            const [one] = asList(param);
            const [x, y] = (one.value as [number, number]) ?? [0, 0];
            return (
              `${one.marker ?? ""} ${escapeHtml(one.seriesName ?? "")}<br/>` +
              `Referencia: ${x.toFixed(2)}<br/>Sensor: ${y.toFixed(2)}`
            );
          },
        },
        xAxis: { ...axisStyle, name: `Referencia: ${axis}`, nameLocation: "middle", nameGap: 30 },
        yAxis: { ...axisStyle, name: `Sensor: ${axis}`, nameLocation: "middle", nameGap: 42 },
        series: [
          {
            name: "Crudo",
            type: "scatter",
            data: raw,
            symbol: "circle",
            symbolSize: 8,
            itemStyle: { color: "#e0a800", opacity: 0.55 },
            markLine: {
              silent: true,
              symbol: "none",
              animation: false,
              lineStyle: { color: DIAGONAL, width: 1.5, type: [6, 4] },
              label: { formatter: "g(x) = x", position: "insideEndTop", color: DIAGONAL },
              data: [[{ coord: [min, min] }, { coord: [max, max] }]],
            },
          },
          {
            name: "Calibrado",
            type: "scatter",
            data: calibrated,
            symbol: "triangle",
            symbolSize: 9,
            itemStyle: { color: "#2563eb", opacity: 0.6 },
          },
        ],
      },
    };
  }, [points, unit, variable]);

  if (!points.length) return null;

  return (
    <div className="mx-auto aspect-square w-full max-w-[460px]">
      <EChart
        option={option}
        height="100%"
        ariaLabel={`Dispersión de ${variable}: sensor frente a referencia`}
        summary={summary}
      />
    </div>
  );
}
