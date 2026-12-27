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
import { Ban, Check, FileDown, LoaderCircle, X, type LucideIcon } from "lucide-react";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ChoiceChip, FieldLabel, inputClass } from "@/components/ui/form";
import { StatusPill, type StatusTone } from "@/components/ui/status-pill";
import type { CatalogSensor, PublicStation } from "@/types/public";

export interface Preload {
  stations: string[];
  sensors: string[];
  variables: string[];
}

const STATE: Record<DownloadState, { label: string; tone: StatusTone; icon: LucideIcon }> = {
  Validating: { label: "Validando", tone: "pending", icon: LoaderCircle },
  Generating: { label: "Generando", tone: "info", icon: LoaderCircle },
  Generated: { label: "Generado", tone: "ok", icon: Check },
  Error: { label: "Error", tone: "crit", icon: X },
  Canceled: { label: "Cancelado", tone: "off", icon: Ban },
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
  // Lo pedido al enviar el formulario: el trabajo del servidor no devuelve los filtros.
  const [requested, setRequested] = useState<[string, string][]>();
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

  const shortDate = (iso: string) => (iso ? iso.split("-").reverse().join("/") : "—");
  const names = (picked: string[], all: string, label: (key: string) => string | undefined) =>
    picked.length ? picked.map((key) => label(key) ?? key).join(", ") : all;
  const summary: [string, string][] = [
    [
      "Estaciones",
      names(
        pickedStations,
        "Todas las estaciones",
        (k) => stations.find((s) => s.code === k)?.name,
      ),
    ],
    [
      "Sensores",
      names(pickedSensors, "Todos los sensores", (k) => catalog.find((s) => s.key === k)?.name),
    ],
    [
      "Variables",
      names(
        pickedVariables,
        "Todas las variables",
        (k) => variables.find(([key]) => key === k)?.[1],
      ),
    ],
    ["Periodo", `${shortDate(from)} a ${shortDate(to)}`],
    ["Formato", format.toUpperCase()],
    [
      "Columnas",
      "Fecha y hora (UTC y Colombia), estación (ID y nombre), sensor, variable, unidad, valor y si fue corregida",
    ],
  ];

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
      setRequested(summary);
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
  const everything = !pickedStations.length && !pickedSensors.length && !pickedVariables.length;
  const errorText = "text-sm leading-5 text-[#b91c1c]";

  const group = (
    legend: string,
    hint: string,
    items: { key: string; label: string }[],
    picked: string[],
    set: (v: string[]) => void,
    field: string,
  ) => (
    <fieldset>
      <legend className="mb-2 text-base font-bold leading-6 text-ink">
        {legend} <span className="ml-1 text-sm font-normal text-ink-soft">{hint}</span>
      </legend>
      <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {items.map((item) => (
          <ChoiceChip
            key={item.key}
            type="checkbox"
            checked={picked.includes(item.key)}
            onChange={(e) => toggle(picked, set, item.key, e.target.checked)}
          >
            {item.label}
          </ChoiceChip>
        ))}
      </div>
      {fields[field] && (
        <p role="alert" className={`mt-1 ${errorText}`}>
          {fields[field]}
        </p>
      )}
    </fieldset>
  );

  return (
    <div className="space-y-6">
      <PageHeader title="Generar archivos de descarga" />

      <Card className="p-4 md:p-6">
        <form onSubmit={submit} className="space-y-7">
          <div>
            <h2 className="text-xl font-bold leading-7 text-ink">Elige qué descargar</h2>
            <p className="mt-1 text-base leading-6 text-ink-soft">
              Si no marcas nada en un grupo, se incluye todo.
              {` El archivo se conserva${config ? ` ${config.retention_hours} horas` : " unas horas"} y solo se guarda el último que generes.`}
            </p>
          </div>

          <fieldset>
            <legend className="mb-2 text-base font-bold leading-6 text-ink">Tipo de archivo</legend>
            <div className="flex flex-wrap gap-2">
              {(["csv", "json"] as const).map((f) => (
                <ChoiceChip
                  key={f}
                  type="radio"
                  name="format"
                  checked={format === f}
                  onChange={() => setFormat(f)}
                  className="min-w-28"
                >
                  {f.toUpperCase()}
                </ChoiceChip>
              ))}
            </div>
            {fields.format && (
              <p role="alert" className={`mt-1 ${errorText}`}>
                {fields.format}
              </p>
            )}
          </fieldset>

          {group(
            "Estaciones",
            "Se incluyen todas.",
            stations.map((s) => ({ key: s.code, label: s.name })),
            pickedStations,
            setPickedStations,
            "stations",
          )}
          {group(
            "Sensores",
            "Se incluyen todos.",
            catalog.map((s) => ({ key: s.key, label: s.name })),
            pickedSensors,
            setPickedSensors,
            "sensors",
          )}
          {group(
            "Variables",
            "Se incluyen todas.",
            variables.map(([key, label]) => ({ key, label })),
            pickedVariables,
            setPickedVariables,
            "variables",
          )}

          <div>
            <div className="grid gap-4 sm:grid-cols-[repeat(2,minmax(0,272px))]">
              <label className="block">
                <FieldLabel>Fecha inicial</FieldLabel>
                <input
                  className={inputClass}
                  type="date"
                  value={from}
                  max={to || undefined}
                  onChange={(e) => setFrom(e.target.value)}
                />
                {fields.date_from && (
                  <span role="alert" className={`mt-1 block ${errorText}`}>
                    {fields.date_from}
                  </span>
                )}
              </label>
              <label className="block">
                <FieldLabel>Fecha final</FieldLabel>
                <input
                  className={inputClass}
                  type="date"
                  value={to}
                  min={from || undefined}
                  onChange={(e) => setTo(e.target.value)}
                />
                {fields.date_to && (
                  <span role="alert" className={`mt-1 block ${errorText}`}>
                    {fields.date_to}
                  </span>
                )}
              </label>
            </div>
            {config && (
              <p className="mt-2 text-sm leading-5 text-ink-soft">
                Máximo {config.max_range_days} días. Fechas en hora de Colombia.
              </p>
            )}
          </div>

          {needsCaptcha && (
            <div>
              <div ref={captchaBox} />
              {fields.captcha_token && (
                <p role="alert" className={`mt-1 ${errorText}`}>
                  {fields.captcha_token}
                </p>
              )}
            </div>
          )}

          <section
            aria-labelledby="resumen-descarga"
            className="flex flex-col gap-4 rounded-xl bg-tint p-4 md:flex-row md:items-end md:justify-between"
          >
            <div className="min-w-0">
              <h3 id="resumen-descarga" className="text-base font-bold leading-6 text-ink">
                {everything
                  ? "Se van a descargar todos los datos del periodo"
                  : "Se van a descargar los datos elegidos del periodo"}
              </h3>
              <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm leading-5">
                {summary.map(([term, value]) => (
                  <div key={term} className="contents">
                    <dt className="text-ink-soft">{term}</dt>
                    <dd className="text-ink">{value}</dd>
                  </div>
                ))}
              </dl>
              {fields.filters && (
                <p role="alert" className={`mt-2 ${errorText}`}>
                  {fields.filters}
                </p>
              )}
              {error && (
                <p role="alert" className={`mt-2 ${errorText}`}>
                  {error}
                </p>
              )}
              {active && (
                <p className="mt-3 text-sm leading-5 text-ink">
                  Espera a que termine el archivo en curso o cancélalo para generar otro.
                </p>
              )}
            </div>
            <Button
              type="submit"
              disabled={busy || active || (needsCaptcha && !token)}
              className="w-full md:w-auto"
            >
              <FileDown size={20} aria-hidden="true" />
              {busy ? "Enviando…" : "Generar archivo"}
            </Button>
          </section>
        </form>
      </Card>

      {job && (
        <Card className="p-4 md:p-6" aria-live="polite">
          <h2 className="text-xl font-bold leading-7 text-ink">Tu archivo</h2>
          <p className="mt-1 text-base leading-6 text-ink-soft">
            {active
              ? "Lo estamos preparando."
              : job.state === "Generated" && !job.expired
                ? "Tu archivo está listo para descargar."
                : "Este es el resultado de tu última solicitud."}
          </p>
          <div className="mt-4 flex flex-col gap-4 border-t border-line pt-4 md:flex-row md:items-center md:justify-between">
            <div className="min-w-0 space-y-1 text-sm leading-5 text-ink-soft">
              <p className="text-base font-bold leading-6 text-ink">
                {requested?.[0][1] ?? "Archivo de datos"}
              </p>
              {requested && (
                <>
                  <p>
                    {requested[1][1]} · {requested[2][1]}
                  </p>
                  <p>
                    {requested[4][1]} · {requested[3][1]}
                  </p>
                </>
              )}
              {active && (
                <div
                  className="mt-2 h-2 w-full max-w-[420px] overflow-hidden rounded-full bg-tint"
                  role="progressbar"
                  aria-label="Avance de la generación"
                  aria-valuenow={job.progress}
                  aria-valuemin={0}
                  aria-valuemax={100}
                >
                  <div
                    className="h-full bg-status-info transition-all"
                    style={{ width: `${job.progress}%` }}
                  />
                </div>
              )}
              {job.state === "Generated" && !job.expired && job.size_bytes !== null && (
                <p>
                  {job.filename} · {formatSize(job.size_bytes)}
                </p>
              )}
              {job.state === "Generated" && job.expired && (
                <p>El archivo venció y se eliminó. Genera uno nuevo.</p>
              )}
              {job.state === "Error" && (
                <p role="alert" className={errorText}>
                  {job.error}
                </p>
              )}
              {job.state === "Canceled" && <p>Se canceló. Puedes generar otro archivo.</p>}
              {downloadError && (
                <p role="alert" className={errorText}>
                  {downloadError}
                </p>
              )}
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <StatusPill
                tone={STATE[job.state].tone}
                icon={STATE[job.state].icon}
                label={
                  active ? `${STATE[job.state].label} ${job.progress} %` : STATE[job.state].label
                }
              />
              {job.can_cancel && (
                <Button type="button" variant="secondary" onClick={cancel}>
                  Cancelar
                </Button>
              )}
              {job.state === "Generated" && !job.expired && job.size_bytes !== null && (
                <Button type="button" onClick={download}>
                  <FileDown size={20} aria-hidden="true" />
                  Descargar
                </Button>
              )}
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}
