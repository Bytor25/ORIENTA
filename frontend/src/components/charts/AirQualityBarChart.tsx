"use client";

import { useMemo } from "react";
import { EChart } from "@/components/charts/EChart";
import { asList, escapeHtml, formatNumber, type TooltipParam } from "@/components/charts/format";
import type { Measurement } from "@/types";

const label = new Intl.DateTimeFormat("es-CO", { day: "2-digit", hour: "2-digit" });

export function AirQualityBarChart({ data }: { data: Measurement[] }) {
  const { option, summary } = useMemo(() => {
    const stride = Math.max(1, Math.ceil(data.length / 30));
    const points = data.filter((_, i) => i % stride === 0);
    const pm = (key: "pm25" | "pm10") => points.map((item) => item[key]);
    const bar = (name: string, key: "pm25" | "pm10", color: string) => ({
      name,
      type: "bar",
      data: pm(key),
      itemStyle: { color, borderRadius: [4, 4, 0, 0] },
    });
    const range = (key: "pm25" | "pm10") => {
      const values = pm(key).flatMap((v) => (v === null ? [] : [v]));
      return values.length
        ? `entre ${formatNumber(Math.min(...values))} y ${formatNumber(Math.max(...values))}`
        : "sin datos";
    };
    return {
      summary:
        `Gráfico de barras de PM2.5 y PM10 en ${points.length} momentos. ` +
        `PM2.5 ${range("pm25")}; PM10 ${range("pm10")}.`,
      option: {
        animation: false,
        grid: { top: 16, right: 16, left: 44, bottom: 48 },
        legend: { bottom: 0 },
        tooltip: {
          trigger: "axis",
          axisPointer: { type: "shadow" },
          formatter: (params: TooltipParam | TooltipParam[]) => {
            const list = asList(params);
            const rows = list.map(
              (p) =>
                `${p.marker ?? ""} ${escapeHtml(p.seriesName ?? "")}: <b>${
                  typeof p.value === "number" ? formatNumber(p.value) : "sin datos"
                }</b>`,
            );
            return `${escapeHtml(list[0]?.name ?? "")}<br/>${rows.join("<br/>")}`;
          },
        },
        xAxis: {
          type: "category",
          data: points.map((item) => label.format(new Date(item.timestamp))),
          axisLabel: { hideOverlap: true },
        },
        yAxis: { type: "value" },
        series: [bar("PM2.5", "pm25", "#b9e768"), bar("PM10", "pm10", "#128267")],
      },
    };
  }, [data]);

  return <EChart option={option} ariaLabel="PM2.5 y PM10 en el tiempo" summary={summary} />;
}
