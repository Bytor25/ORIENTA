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
    <tr className="border-t border-line">
      <th scope="row" className="py-2 pr-3 text-left font-normal text-ink-soft" title={hint}>
        {label}
      </th>
      <td className="py-2 text-right tabular-nums">
        {num(raw, digits)}
        {raw !== null && raw !== undefined && suffix}
      </td>
      <td className="py-2 pl-3 text-right font-bold tabular-nums">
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
    <table className="w-full text-base">
      <thead>
        <tr className="bg-canvas text-sm text-ink">
          <th className="py-2 pl-2 text-left font-bold" />
          <th className="py-2 text-right font-bold">Crudo</th>
          <th className="py-2 pl-3 pr-2 text-right font-bold">Calibrado</th>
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
      <Card className="p-4 md:p-6">
        <h3 className="text-xl font-bold leading-7 text-ink">{model.label}</h3>
        <p
          role="alert"
          className="mt-3 rounded-xl border border-status-crit bg-surface px-4 py-3 text-base text-[#b91c1c]"
        >
          {model.error ?? "Este modelo no produjo resultados."}
        </p>
      </Card>
    );
  }

  const better = model.improved_r2;
  return (
    <Card className="space-y-4 p-4 md:p-6">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h3 className="text-xl font-bold leading-7 text-ink">{model.label}</h3>
        {better !== null && (
          <span
            className={`rounded-full px-3 py-1 text-sm font-bold ${
              better ? "bg-tint text-ink" : "bg-cream text-ink"
            }`}
          >
            {better ? "Mejora al sensor crudo" : "No mejora al sensor crudo"}
          </span>
        )}
      </div>
      <MetricsTable raw={model.raw} calibrated={model.calibrated} unit={unit} />
      <ScatterPanel points={model.points} unit={unit} variable={variable} />
      {model.out_of_range_fraction !== null && model.out_of_range_fraction > 0.1 && (
        <p className="rounded-xl bg-cream px-4 py-3 text-sm leading-5 text-ink">
          {Math.round(model.out_of_range_fraction * 100)} % de los datos de prueba salen del rango
          del entrenamiento: la gráfica puede exagerar o esconder errores.
        </p>
      )}
      <p className="text-sm leading-5 text-ink-soft">
        Entrenamiento: {num(model.train_seconds, 2)} s · Tamaño:{" "}
        {Math.round((model.model_bytes ?? 0) / 1024)} KB · Predicción:{" "}
        {num(model.predict_ms_per_1000, 2)} ms por 1.000 lecturas · {model.raw.n} puntos de prueba
        (se grafica una muestra de {model.points.length})
      </p>
      <div className="flex flex-wrap items-center gap-3 border-t border-line pt-4">
        <Button type="button" variant="secondary" onClick={download} disabled={!model.can_download}>
          <Download size={20} aria-hidden="true" />
          Descargar modelo ({model.export_format === "json" ? ".json" : ".joblib"})
        </Button>
        {error && (
          <p role="alert" className="text-sm text-[#b91c1c]">
            {error}
          </p>
        )}
      </div>
    </Card>
  );
}
