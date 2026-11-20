"use client";

import { useState } from "react";
import { Download } from "lucide-react";
import { API_BASE_URL } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { Button } from "@/features/admin/ui";
import { ScatterPanel } from "@/features/calibration/ScatterPanel";
import type { Metrics, ModelResult } from "@/features/calibration/types";

const num = (value: number | null | undefined, digits = 2) =>
  value === null || value === undefined ? "—" : value.toFixed(digits);

function MetricRow({
  label,
  raw,
  calibrated,
  digits = 2,
  suffix = "",
  hint,
}: {
  label: string;
  raw: number | null | undefined;
  calibrated: number | null | undefined;
  digits?: number;
  suffix?: string;
  hint?: string;
}) {
  return (
    <tr className="border-t border-slate-100">
      <th scope="row" className="py-1.5 pr-3 text-left font-medium text-slate-600" title={hint}>
        {label}
      </th>
      <td className="py-1.5 text-right tabular-nums">
        {num(raw, digits)}
        {raw !== null && raw !== undefined && suffix}
      </td>
      <td className="py-1.5 pl-3 text-right font-semibold tabular-nums">
        {num(calibrated, digits)}
        {calibrated !== null && calibrated !== undefined && suffix}
      </td>
    </tr>
  );
}

function MetricsTable({
  raw,
  calibrated,
  unit,
}: {
  raw: Metrics;
  calibrated: Metrics;
  unit: string;
}) {
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="text-xs uppercase tracking-wide text-slate-400">
          <th className="text-left font-semibold" />
          <th className="text-right font-semibold">Crudo</th>
          <th className="pl-3 text-right font-semibold">Calibrado</th>
        </tr>
      </thead>
      <tbody>
        <MetricRow
          label="R² (contra la diagonal)"
          raw={raw.r2}
          calibrated={calibrated.r2}
          digits={3}
          hint="1 = todos los puntos sobre g(x) = x; puede ser negativo"
        />
        <MetricRow label="RMSE" raw={raw.rmse} calibrated={calibrated.rmse} suffix={` ${unit}`} />
        <MetricRow label="MAE" raw={raw.mae} calibrated={calibrated.mae} suffix={` ${unit}`} />
        <MetricRow
          label="Sesgo"
          raw={raw.bias}
          calibrated={calibrated.bias}
          suffix={` ${unit}`}
          hint="Positivo: sobrestima; negativo: subestima"
        />
        <MetricRow
          label="Pendiente"
          raw={raw.slope}
          calibrated={calibrated.slope}
          hint="1 = misma inclinación que la diagonal"
        />
      </tbody>
    </table>
  );
}

/** Resultado de un modelo: métricas, gráfica de prueba, costo y descarga (HU-4.3.3, HU-4.4.2). */
export function ModelCard({
  runId,
  model,
  unit,
  variable,
}: {
  runId: string;
  model: ModelResult;
  unit: string;
  variable: string;
}) {
  const [error, setError] = useState("");

  async function download() {
    setError("");
    try {
      const response = await fetch(
        `${API_BASE_URL}/admin/calibration/runs/${runId}/models/${model.key}/download`,
        { credentials: "include" },
      );
      if (!response.ok) throw new Error();
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `modelo_${model.key}.${model.export_format}`;
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setError("No se pudo descargar el modelo. Puede que el resultado ya haya vencido.");
    }
  }

  if (model.error || !model.raw || !model.calibrated) {
    return (
      <Card>
        <h3 className="text-lg font-bold">{model.label}</h3>
        <p role="alert" className="mt-3 rounded-xl bg-red-50 px-4 py-3 text-sm text-red-700">
          {model.error ?? "Este modelo no produjo resultados."}
        </p>
      </Card>
    );
  }

  const better = model.improved_r2;
  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="text-lg font-bold">{model.label}</h3>
        {better !== null && (
          <span
            className={`rounded-full px-2.5 py-1 text-xs font-semibold ${
              better ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-800"
            }`}
          >
            {better ? "Mejora al sensor crudo" : "No mejora al sensor crudo"}
          </span>
        )}
      </div>
      <MetricsTable raw={model.raw} calibrated={model.calibrated} unit={unit} />
      <ScatterPanel points={model.points} unit={unit} variable={variable} />
      {model.out_of_range_fraction !== null && model.out_of_range_fraction > 0.1 && (
        <p className="rounded-xl bg-amber-50 px-3 py-2 text-xs text-amber-900">
          {Math.round(model.out_of_range_fraction * 100)} % de los datos de prueba salen del rango
          del entrenamiento: la gráfica puede exagerar o esconder errores.
        </p>
      )}
      <p className="text-xs text-slate-500">
        Entrenamiento: {num(model.train_seconds, 2)} s · Tamaño:{" "}
        {Math.round((model.model_bytes ?? 0) / 1024)} KB · Predicción:{" "}
        {num(model.predict_ms_per_1000, 2)} ms por 1.000 lecturas · {model.raw.n} puntos de prueba
        (se grafica una muestra de {model.points.length})
      </p>
      <div className="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-4">
        <Button type="button" variant="ghost" onClick={download} disabled={!model.can_download}>
          <Download size={14} className="mr-1 inline" />
          Descargar modelo ({model.export_format === "json" ? ".json" : ".joblib"})
        </Button>
        {error && (
          <p role="alert" className="text-xs text-red-600">
            {error}
          </p>
        )}
      </div>
    </Card>
  );
}
