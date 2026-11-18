"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  adminGet,
  adminSend,
  AdminApiError,
  API_BASE_URL,
  type DownloadConfig,
  type DownloadJob,
  type DownloadState,
} from "@/api/admin";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { IndicativeNotice } from "@/components/ui/IndicativeNotice";
import { Button, Field, inputClass, PageHeader } from "@/features/admin/ui";
import { cn } from "@/lib/utils";
import type { CatalogSensor, PublicStation } from "@/types/public";

export interface Preload {
  stations: string[];
  sensors: string[];
  variables: string[];
}

const STATE: Record<DownloadState, { label: string; cls: string }> = {
  Validating: { label: "Validando", cls: "bg-violet-50 text-violet-700 ring-violet-600/20" },
  Generating: { label: "Generando", cls: "bg-blue-50 text-blue-700 ring-blue-600/20" },
  Generated: { label: "Generado", cls: "bg-emerald-50 text-emerald-700 ring-emerald-600/20" },
  Error: { label: "Error", cls: "bg-red-50 text-red-700 ring-red-600/20" },
  Canceled: { label: "Cancelado", cls: "bg-slate-100 text-slate-700 ring-slate-500/20" },
};

// Fecha de hoy y de hace una semana en hora de Colombia (UTC-5), formato AAAA-MM-DD.
function colombiaDate(offsetDays = 0) {
  const now = new Date(Date.now() - 5 * 3600_000 - offsetDays * 86_400_000);
  return now.toISOString().slice(0, 10);
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

declare global {
  interface Window {
    turnstile?: {
      render: (el: HTMLElement, opts: Record<string, unknown>) => string;
      reset: (id?: string) => void;
    };
  }
}

/** Generación de archivos CSV o JSON (V-05): formulario, avance, cancelación y descarga. */
export function DownloadsClient({ preload }: { preload: Preload }) {
  const [stations, setStations] = useState<PublicStation[]>([]);
  const [catalog, setCatalog] = useState<CatalogSensor[]>([]);
  const [config, setConfig] = useState<DownloadConfig>();
  const [format, setFormat] = useState<"csv" | "json">("csv");
  const [pickedStations, setPickedStations] = useState<string[]>(preload.stations);
  const [pickedSensors, setPickedSensors] = useState<string[]>(preload.sensors);
  const [pickedVariables, setPickedVariables] = useState<string[]>(preload.variables);
  const [from, setFrom] = useState(colombiaDate(6));
  const [to, setTo] = useState(colombiaDate());
  const [token, setToken] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [job, setJob] = useState<DownloadJob>();
  const [downloadError, setDownloadError] = useState("");
  const captchaBox = useRef<HTMLDivElement>(null);
  const widget = useRef<string | undefined>(undefined);

  useEffect(() => {
    const controller = new AbortController();
    publicApi
      .stations(controller.signal)
      .then(setStations)
      .catch(() => undefined);
    publicApi
      .catalog(controller.signal)
      .then(setCatalog)
      .catch(() => undefined);
    adminGet<DownloadConfig>("/public/downloads/config", controller.signal)
      .then(setConfig)
      .catch(() => undefined);
    return () => controller.abort();
  }, []);

  // Captcha (solo si el servidor lo exige). El proveedor se carga bajo demanda.
  useEffect(() => {
    if (config?.captcha_provider !== "turnstile" || !config.captcha_site_key) return;
    const render = () => {
      if (captchaBox.current && window.turnstile && widget.current === undefined) {
        widget.current = window.turnstile.render(captchaBox.current, {
          sitekey: config.captcha_site_key,
          callback: (t: string) => setToken(t),
          "expired-callback": () => setToken(""),
        });
      }
    };
    if (window.turnstile) return render();
    const script = document.createElement("script");
    script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
    script.async = true;
    script.onload = render;
    document.head.appendChild(script);
  }, [config]);

  // Mientras la generación esté activa se consulta su avance cada segundo.
  const active = job?.state === "Validating" || job?.state === "Generating";
  useEffect(() => {
    if (!job || !active) return;
    const timer = setInterval(() => {
      adminGet<DownloadJob>(`/public/downloads/${job.id}`)
        .then(setJob)
        .catch(() => undefined);
    }, 1000);
    return () => clearInterval(timer);
  }, [job, active]);

  const variables = useMemo(() => {
    const source = pickedSensors.length
      ? catalog.filter((s) => pickedSensors.includes(s.key))
      : catalog;
    const seen = new Map<string, string>();
    source.forEach((s) => s.variables.forEach((v) => seen.set(v.key, `${v.name} (${v.unit})`)));
    return [...seen.entries()];
  }, [catalog, pickedSensors]);

  const toggle = (list: string[], set: (v: string[]) => void, key: string, on: boolean) =>
    set(on ? [...list, key] : list.filter((k) => k !== key));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setFields({});
    setDownloadError("");
    setBusy(true);
    try {
      const created = await adminSend<DownloadJob>("POST", "/public/downloads", {
        format,
        stations: pickedStations,
        sensors: pickedSensors,
        variables: pickedVariables.filter((v) => variables.some(([k]) => k === v)),
        date_from: from || null,
        date_to: to || null,
        captcha_token: token || null,
      });
      setJob(created);
      if (widget.current !== undefined) {
        window.turnstile?.reset(widget.current);
        setToken("");
      }
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setError(Object.keys(err.fields).length ? "Revise los campos marcados" : err.message);
      } else setError("No fue posible iniciar la generación");
    } finally {
      setBusy(false);
    }
  }

  const cancel = useCallback(async () => {
    if (!job) return;
    try {
      setJob(await adminSend<DownloadJob>("POST", `/public/downloads/${job.id}/cancel`));
    } catch (err) {
      setError(err instanceof AdminApiError ? err.message : "No fue posible cancelar");
    }
  }, [job]);

  async function download() {
    if (!job) return;
    setDownloadError("");
    try {
      const response = await fetch(`${API_BASE_URL}/public/downloads/${job.id}/file`);
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail ?? "No fue posible descargar el archivo");
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = job.filename ?? `datos.${job.format}`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setDownloadError((err as Error).message);
    }
  }

  const needsCaptcha = Boolean(config?.captcha_provider);

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="DATOS ABIERTOS" title="Generar archivos de descarga" />
      <p className="max-w-3xl text-sm text-slate-500">
        Elija las estaciones, los datos y las fechas, y descargue los registros en CSV o JSON. El
        archivo se conserva
        {config ? ` ${config.retention_hours} horas` : " unas horas"} y solo se guarda el último que
        genere.
      </p>

      <Card className="max-w-3xl">
        <form onSubmit={submit} className="space-y-5">
          <fieldset>
            <legend className="text-sm font-medium text-slate-700">Tipo de archivo</legend>
            <div className="mt-2 flex gap-5 text-sm">
              {(["csv", "json"] as const).map((f) => (
                <label key={f} className="flex items-center gap-2">
                  <input
                    type="radio"
                    name="format"
                    checked={format === f}
                    onChange={() => setFormat(f)}
                  />
                  {f.toUpperCase()}
                </label>
              ))}
            </div>
            {fields.format && (
              <p role="alert" className="mt-1 text-xs text-red-600">
                {fields.format}
              </p>
            )}
          </fieldset>

          <fieldset>
            <legend className="text-sm font-medium text-slate-700">
              Estaciones <span className="font-normal text-slate-400">(sin selección: todas)</span>
            </legend>
            <div className="mt-2 flex flex-wrap gap-x-5 gap-y-2">
              {stations.map((s) => (
                <label key={s.code} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={pickedStations.includes(s.code)}
                    onChange={(e) =>
                      toggle(pickedStations, setPickedStations, s.code, e.target.checked)
                    }
                  />
                  {s.name}
                </label>
              ))}
            </div>
            {fields.stations && (
              <p role="alert" className="mt-1 text-xs text-red-600">
                {fields.stations}
              </p>
            )}
          </fieldset>

          <fieldset>
            <legend className="text-sm font-medium text-slate-700">
              Sensores <span className="font-normal text-slate-400">(sin selección: todos)</span>
            </legend>
            <div className="mt-2 flex flex-wrap gap-x-5 gap-y-2">
              {catalog.map((s) => (
                <label key={s.key} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={pickedSensors.includes(s.key)}
                    onChange={(e) =>
                      toggle(pickedSensors, setPickedSensors, s.key, e.target.checked)
                    }
                  />
                  {s.name}
                </label>
              ))}
            </div>
            {fields.sensors && (
              <p role="alert" className="mt-1 text-xs text-red-600">
                {fields.sensors}
              </p>
            )}
          </fieldset>

          <fieldset>
            <legend className="text-sm font-medium text-slate-700">
              Variables <span className="font-normal text-slate-400">(sin selección: todas)</span>
            </legend>
            <div className="mt-2 flex flex-wrap gap-x-5 gap-y-2">
              {variables.map(([key, label]) => (
                <label key={key} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={pickedVariables.includes(key)}
                    onChange={(e) =>
                      toggle(pickedVariables, setPickedVariables, key, e.target.checked)
                    }
                  />
                  {label}
                </label>
              ))}
            </div>
            {fields.variables && (
              <p role="alert" className="mt-1 text-xs text-red-600">
                {fields.variables}
              </p>
            )}
          </fieldset>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Fecha inicial" error={fields.date_from}>
              <input
                className={inputClass}
                type="date"
                value={from}
                max={to || undefined}
                onChange={(e) => setFrom(e.target.value)}
              />
            </Field>
            <Field
              label="Fecha final"
              error={fields.date_to}
              hint={
                config
                  ? `Máximo ${config.max_range_days} días. Fechas en hora de Colombia.`
                  : undefined
              }
            >
              <input
                className={inputClass}
                type="date"
                value={to}
                min={from || undefined}
                onChange={(e) => setTo(e.target.value)}
              />
            </Field>
          </div>

          {needsCaptcha && (
            <div>
              <div ref={captchaBox} />
              {fields.captcha_token && (
                <p role="alert" className="mt-1 text-xs text-red-600">
                  {fields.captcha_token}
                </p>
              )}
            </div>
          )}

          {fields.filters && (
            <p role="alert" className="text-sm text-red-600">
              {fields.filters}
            </p>
          )}
          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <Button type="submit" disabled={busy || active || (needsCaptcha && !token)}>
            {busy ? "Enviando…" : "Generar archivo"}
          </Button>
        </form>
      </Card>

      {job && (
        <Card className="max-w-3xl" aria-live="polite">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="font-bold">Generación</h2>
            <span
              className={cn(
                "rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset",
                STATE[job.state].cls,
              )}
            >
              {STATE[job.state].label}
            </span>
            {job.can_cancel && (
              <Button
                type="button"
                variant="ghost"
                className="ml-auto px-3 py-1 text-xs"
                onClick={cancel}
              >
                Cancelar
              </Button>
            )}
          </div>

          {(job.state === "Validating" || job.state === "Generating") && (
            <div className="mt-4">
              <div
                className="h-2 overflow-hidden rounded-full bg-slate-100"
                role="progressbar"
                aria-valuenow={job.progress}
                aria-valuemin={0}
                aria-valuemax={100}
              >
                <div
                  className="h-full bg-blue-500 transition-all"
                  style={{ width: `${job.progress}%` }}
                />
              </div>
              <p className="mt-1 text-xs text-slate-500">{job.progress}%</p>
            </div>
          )}

          {job.state === "Generated" && !job.expired && job.size_bytes !== null && (
            <div className="mt-4 flex flex-wrap items-center gap-4">
              <p className="text-sm text-slate-600">
                {job.filename} · {formatSize(job.size_bytes)}
              </p>
              <Button type="button" onClick={download}>
                Descargar
              </Button>
            </div>
          )}
          {job.state === "Generated" && job.expired && (
            <p className="mt-4 text-sm text-slate-600">
              El archivo venció y se eliminó. Genere uno nuevo.
            </p>
          )}
          {job.state === "Error" && (
            <p role="alert" className="mt-4 text-sm text-red-600">
              {job.error}
            </p>
          )}
          {job.state === "Canceled" && (
            <p className="mt-4 text-sm text-slate-600">Se canceló. Puede generar otro archivo.</p>
          )}
          {downloadError && (
            <p role="alert" className="mt-3 text-sm text-red-600">
              {downloadError}
            </p>
          )}
        </Card>
      )}

      <IndicativeNotice />
    </div>
  );
}
