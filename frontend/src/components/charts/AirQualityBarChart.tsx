"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Measurement } from "@/types";

export function AirQualityBarChart({ data }: { data: Measurement[] }) {
  const stride = Math.max(1, Math.ceil(data.length / 30));
  const points = data
    .filter((_, i) => i % stride === 0)
    .map((item) => ({
      ...item,
      label: new Intl.DateTimeFormat("es-CO", {
        day: "2-digit",
        hour: "2-digit",
      }).format(new Date(item.timestamp)),
    }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={points} margin={{ left: -20 }}>
          <CartesianGrid stroke="#e8efec" strokeDasharray="4 4" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fontSize: 11, fill: "#70817c" }}
            minTickGap={30}
            axisLine={false}
            tickLine={false}
          />
          <YAxis tick={{ fontSize: 11, fill: "#70817c" }} axisLine={false} tickLine={false} />
          <Tooltip contentStyle={{ borderRadius: 12, border: "1px solid #e5ece9" }} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="pm25" name="PM2.5" fill="#b9e768" radius={[4, 4, 0, 0]} />
          <Bar dataKey="pm10" name="PM10" fill="#128267" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
