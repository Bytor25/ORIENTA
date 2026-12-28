"use client";

import { useEffect, useId, useRef } from "react";
import type { ECharts, EChartsCoreOption } from "echarts/core";
import { cn } from "@/lib/utils";

const LOADING_STYLE = { text: "Cargando…", color: "#128267", textColor: "#70817c" };

export interface EChartProps {
  option: EChartsCoreOption;
  height?: number | string;
  loading?: boolean;
  onReady?: (chart: ECharts) => void;
  /** Qué muestra la gráfica (RNF-02): lo lee el lector de pantalla. */
  ariaLabel: string;
  /** Resumen en texto de los datos, para quien no puede ver la gráfica. */
  summary?: string;
  className?: string;
}

/**
 * Envoltorio de ECharts: crea la instancia en el navegador, la redimensiona con su contenedor y la
 * libera al desmontarse. ECharts se descarga de forma diferida (no entra en el JS inicial ni en el
 * servidor). Es la única puerta de entrada a la librería: páginas y features usan los componentes
 * de components/charts, no ECharts.
 */
export function EChart({
  option,
  height = 288,
  loading = false,
  onReady,
  ariaLabel,
  summary,
  className,
}: EChartProps) {
  const host = useRef<HTMLDivElement>(null);
  const chart = useRef<ECharts | null>(null);
  const latest = useRef({ option, loading, onReady });
  const summaryId = useId();

  useEffect(() => {
    let cancelled = false;
    let observer: ResizeObserver | undefined;
    import("@/components/charts/echarts-setup").then(({ init, THEME_NAME }) => {
      if (cancelled || !host.current) return;
      const instance = init(host.current, THEME_NAME, { renderer: "canvas" });
      chart.current = instance;
      instance.setOption(latest.current.option);
      if (latest.current.loading) instance.showLoading("default", LOADING_STYLE);
      observer = new ResizeObserver(() => instance.resize());
      observer.observe(host.current);
      latest.current.onReady?.(instance);
    });
    return () => {
      cancelled = true;
      observer?.disconnect();
      chart.current?.dispose();
      chart.current = null;
    };
  }, []);

  useEffect(() => {
    latest.current = { ...latest.current, option };
    chart.current?.setOption(option, { notMerge: true });
  }, [option]);

  useEffect(() => {
    latest.current = { ...latest.current, loading };
    if (loading) chart.current?.showLoading("default", LOADING_STYLE);
    else chart.current?.hideLoading();
  }, [loading]);

  return (
    <>
      <div
        ref={host}
        role="img"
        aria-label={ariaLabel}
        aria-describedby={summary ? summaryId : undefined}
        className={cn("w-full", className)}
        style={{ height }}
      />
      {summary && (
        <p id={summaryId} className="sr-only">
          {summary}
        </p>
      )}
    </>
  );
}
