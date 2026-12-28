"use client";

import { useMemo } from "react";
import { TimeSeriesMultiChart, type TimeSeries } from "@/components/charts/TimeSeriesMultiChart";
import type { Measurement } from "@/types";

export function TimeSeriesChart({
  data,
  compact = false,
}: {
  data: Measurement[];
  compact?: boolean;
}) {
  const series = useMemo<TimeSeries[]>(() => {
    const points = (key: "temperature" | "humidity") =>
      data.map((item) => ({ time: new Date(item.timestamp).getTime(), value: item[key] }));
    return [
      {
        id: "temperature",
        name: "Temp. degC",
        color: "#128267",
        smooth: true,
        points: points("temperature"),
      },
      {
        id: "humidity",
        name: "Humedad %",
        color: "#4d8ed9",
        smooth: true,
        points: points("humidity"),
      },
    ];
  }, [data]);

  return (
    <TimeSeriesMultiChart
      series={series}
      granularity={compact ? "clock" : "hour"}
      zoom={false}
      ariaLabel="Temperatura y humedad en el tiempo"
    />
  );
}
