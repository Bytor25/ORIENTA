"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Measurement } from "@/types";

export function TimeSeriesChart({
  data,
  compact = false,
}: {
  data: Measurement[];
  compact?: boolean;
}) {
  const points = data.map((item) => ({
    ...item,
    label: new Intl.DateTimeFormat(
      "es-CO",
      compact
        ? { hour: "2-digit", minute: "2-digit" }
        : { day: "2-digit", month: "short", hour: "2-digit" },
    ).format(new Date(item.timestamp)),
  }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={points} margin={{ top: 8, right: 8, left: -22, bottom: 0 }}>
          <CartesianGrid stroke="#e8efec" strokeDasharray="4 4" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: "#70817c" }}
            minTickGap={35}
            axisLine={false}
            tickLine={false}
          />
          <YAxis tick={{ fontSize: 11, fill: "#70817c" }} axisLine={false} tickLine={false} />
          <Tooltip
            contentStyle={{
              borderRadius: 12,
              border: "1px solid #e5ece9",
              boxShadow: "0 8px 24px #1232",
            }}
          />
          <Legend wrapperStyle={{ fontSize: 12, paddingTop: 12 }} />
          <Line
            type="monotone"
            dataKey="temperature"
            name="Temp. degC"
            stroke="#128267"
            strokeWidth={2.5}
            dot={false}
          />
          <Line
            type="monotone"
            dataKey="humidity"
            name="Humedad %"
            stroke="#4d8ed9"
            strokeWidth={2.5}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
