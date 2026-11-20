"use client";

import {
  CartesianGrid,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface Props {
  points: [number, number, number][];
  unit: string;
  variable: string;
}

/**
 * Crudo y calibrado frente a la referencia, con la diagonal g(x) = x. La referencia va en el eje x y los
 * dos ejes comparten rango, para que la diagonal se vea a 45° y la comparación sea honesta.
 */
export function ScatterPanel({ points, unit, variable }: Props) {
  const raw = points.map(([ref, rawValue]) => ({ x: ref, y: rawValue }));
  const calibrated = points.map(([ref, , cal]) => ({ x: ref, y: cal }));
  const all = points.flatMap(([ref, r, c]) => [ref, r, c]);
  const low = Math.min(...all);
  const high = Math.max(...all);
  const pad = (high - low) * 0.05 || 1;
  const domain: [number, number] = [Math.floor(low - pad), Math.ceil(high + pad)];
  const axis = `${variable} (${unit})`;

  return (
    <div className="mx-auto aspect-square w-full max-w-[460px]">
      <ResponsiveContainer width="100%" height="100%">
        <ScatterChart margin={{ top: 8, right: 16, bottom: 28, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis
            type="number"
            dataKey="x"
            domain={domain}
            allowDataOverflow
            label={{ value: `Referencia: ${axis}`, position: "insideBottom", offset: -16 }}
            tick={{ fontSize: 11 }}
          />
          <YAxis
            type="number"
            dataKey="y"
            domain={domain}
            allowDataOverflow
            width={52}
            label={{ value: `Sensor: ${axis}`, angle: -90, position: "insideLeft" }}
            tick={{ fontSize: 11 }}
          />
          <Tooltip
            cursor={{ strokeDasharray: "3 3" }}
            formatter={(value) => (typeof value === "number" ? value.toFixed(2) : String(value))}
          />
          <Legend verticalAlign="top" height={28} />
          <ReferenceLine
            segment={[
              { x: domain[0], y: domain[0] },
              { x: domain[1], y: domain[1] },
            ]}
            stroke="#64748b"
            strokeDasharray="6 4"
            ifOverflow="hidden"
            label={{ value: "g(x) = x", position: "insideTopLeft", fontSize: 11, fill: "#64748b" }}
          />
          <Scatter name="Crudo" data={raw} fill="#e0a800" shape="circle" fillOpacity={0.55} />
          <Scatter
            name="Calibrado"
            data={calibrated}
            fill="#2563eb"
            shape="triangle"
            fillOpacity={0.6}
          />
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}
