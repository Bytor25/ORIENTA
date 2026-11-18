"use client";

import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, AdminApiError, type AdminStation } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { Button, inputClass, PageHeader } from "@/features/admin/ui";

interface Setting {
  key: string;
  label: string;
  value: number;
  default: number;
  minimum: number;
  maximum: number;
}
interface Override {
  station_id: number;
  station_code: string;
  warning: number;
  critical: number;
}
interface Threshold {
  variable: string;
  name: string;
  unit: string;
  warning: number | null;
  critical: number | null;
  overrides: Override[];
}

const num = (text: string) => (text.trim() === "" ? null : Number(text.replace(",", ".")));

export function ConfigClient() {
  return (
    <div className="space-y-8">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Configuración" />
      <SettingsSection />
      <ThresholdsSection />
    </div>
  );
}

function Message({ ok, text }: { ok: boolean; text: string }) {
  if (!text) return null;
  return (
    <p
      role={ok ? "status" : "alert"}
      className={ok ? "text-sm text-emerald-700" : "text-sm text-red-600"}
    >
      {text}
    </p>
  );
}

function SettingsSection() {
  const [settings, setSettings] = useState<Setting[]>();
  const [draft, setDraft] = useState<Record<string, string>>({});
  const [fields, setFields] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState({ ok: true, text: "" });
  const [error, setError] = useState("");

  const load = useCallback(() => {
    adminGet<Setting[]>("/admin/settings")
      .then((s) => {
        setSettings(s);
        setDraft(Object.fromEntries(s.map((x) => [x.key, String(x.value)])));
      })
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setFields({});
    try {
      const values = Object.fromEntries(Object.entries(draft).map(([k, v]) => [k, Number(v)]));
      setSettings(await adminSend<Setting[]>("PUT", "/admin/settings", { values }));
      setMsg({ ok: true, text: "Cambios guardados" });
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setMsg({
          ok: false,
          text: Object.keys(err.fields).length ? "Revise los campos marcados" : err.message,
        });
      }
    }
  }

  if (error) return <ErrorState message={error} />;
  if (!settings) return <LoadingState />;

  return (
    <Card>
      <h2 className="text-lg font-bold">Parámetros del sistema</h2>
      <form onSubmit={save} className="mt-4 space-y-4">
        {settings.map((s) => (
          <label key={s.key} className="block text-sm font-medium text-slate-700">
            {s.label}
            <input
              className={`${inputClass} max-w-xs`}
              type="number"
              min={s.minimum}
              max={s.maximum}
              value={draft[s.key] ?? ""}
              onChange={(e) => setDraft({ ...draft, [s.key]: e.target.value })}
            />
            <span className="mt-1 block text-xs font-normal text-slate-400">
              Entre {s.minimum} y {s.maximum}; por defecto {s.default}
            </span>
            {fields[s.key] && (
              <span role="alert" className="block text-xs font-normal text-red-600">
                {fields[s.key]}
              </span>
            )}
          </label>
        ))}
        <div className="flex items-center gap-3">
          <Button type="submit">Guardar parámetros</Button>
          <Message {...msg} />
        </div>
      </form>
    </Card>
  );
}

function ThresholdsSection() {
  const [rows, setRows] = useState<Threshold[]>();
  const [stations, setStations] = useState<AdminStation[]>([]);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    adminGet<Threshold[]>("/admin/thresholds")
      .then(setRows)
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(() => {
    load();
    adminGet<AdminStation[]>("/admin/stations")
      .then(setStations)
      .catch(() => undefined);
  }, [load]);

  if (error) return <ErrorState message={error} />;
  if (!rows) return <LoadingState />;

  return (
    <Card>
      <h2 className="text-lg font-bold">Umbrales de alerta</h2>
      <p className="mt-1 text-sm text-slate-500">
        Se genera una alerta cuando el valor supera el umbral. Sin umbral, la variable no genera
        alertas de este tipo. Estos valores definen el color de las estaciones en el mapa: son una
        decisión de la plataforma, no una norma oficial.
      </p>
      <div className="mt-4 space-y-4">
        {rows.map((r) => (
          <ThresholdRow key={r.variable} row={r} stations={stations} onChange={load} />
        ))}
      </div>
    </Card>
  );
}

function ThresholdRow({
  row,
  stations,
  onChange,
}: {
  row: Threshold;
  stations: AdminStation[];
  onChange: () => void;
}) {
  const [warning, setWarning] = useState(row.warning === null ? "" : String(row.warning));
  const [critical, setCritical] = useState(row.critical === null ? "" : String(row.critical));
  const [msg, setMsg] = useState({ ok: true, text: "" });
  const [station, setStation] = useState("");
  const [oWarning, setOWarning] = useState("");
  const [oCritical, setOCritical] = useState("");

  async function run(action: () => Promise<unknown>, done: string) {
    try {
      await action();
      setMsg({ ok: true, text: done });
      onChange();
    } catch (e) {
      setMsg({
        ok: false,
        text:
          e instanceof AdminApiError
            ? (Object.values(e.fields)[0] ?? e.message)
            : "No fue posible guardar",
      });
    }
  }

  const base = `/admin/thresholds/${row.variable}`;
  const small = `${inputClass} w-28`;

  return (
    <div className="rounded-xl border border-slate-100 p-4">
      <h3 className="font-semibold">
        {row.name} <span className="text-sm font-normal text-slate-400">({row.unit})</span>
      </h3>
      <div className="mt-3 flex flex-wrap items-end gap-3">
        <label className="text-xs text-slate-500">
          Advertencia
          <input
            className={small}
            inputMode="decimal"
            value={warning}
            onChange={(e) => setWarning(e.target.value)}
          />
        </label>
        <label className="text-xs text-slate-500">
          Crítico
          <input
            className={small}
            inputMode="decimal"
            value={critical}
            onChange={(e) => setCritical(e.target.value)}
          />
        </label>
        <Button
          onClick={() =>
            run(
              () => adminSend("PUT", base, { warning: num(warning), critical: num(critical) }),
              "Umbral guardado",
            )
          }
        >
          Guardar
        </Button>
        {(row.warning !== null || row.critical !== null) && (
          <Button
            variant="ghost"
            onClick={() =>
              run(async () => {
                await adminSend("DELETE", base);
                setWarning("");
                setCritical("");
              }, "Umbral quitado")
            }
          >
            Quitar
          </Button>
        )}
        <Message {...msg} />
      </div>

      {row.overrides.length > 0 && (
        <ul className="mt-3 space-y-1 text-sm">
          {row.overrides.map((o) => (
            <li key={o.station_id} className="flex flex-wrap items-center gap-3">
              <span className="text-slate-600">
                {o.station_code}: advertencia {o.warning}, crítico {o.critical}
              </span>
              <button
                className="text-xs text-red-600 hover:underline"
                onClick={() =>
                  run(
                    () =>
                      adminSend(
                        "DELETE",
                        `/admin/stations/${o.station_id}${base.replace("/admin", "")}`,
                      ),
                    "Excepción quitada",
                  )
                }
              >
                Quitar
              </button>
            </li>
          ))}
        </ul>
      )}

      <details className="mt-3">
        <summary className="cursor-pointer text-xs font-semibold text-leaf">
          Excepción para una estación
        </summary>
        <div className="mt-2 flex flex-wrap items-end gap-3">
          <label className="text-xs text-slate-500">
            Estación
            <select
              className={`${inputClass} w-56`}
              value={station}
              onChange={(e) => setStation(e.target.value)}
            >
              <option value="">Elegir…</option>
              {stations.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-xs text-slate-500">
            Advertencia
            <input
              className={small}
              inputMode="decimal"
              value={oWarning}
              onChange={(e) => setOWarning(e.target.value)}
            />
          </label>
          <label className="text-xs text-slate-500">
            Crítico
            <input
              className={small}
              inputMode="decimal"
              value={oCritical}
              onChange={(e) => setOCritical(e.target.value)}
            />
          </label>
          <Button
            variant="ghost"
            disabled={!station}
            onClick={() =>
              run(
                () =>
                  adminSend("PUT", `/admin/stations/${station}/thresholds/${row.variable}`, {
                    warning: num(oWarning),
                    critical: num(oCritical),
                  }),
                "Excepción guardada",
              )
            }
          >
            Guardar excepción
          </Button>
        </div>
      </details>
    </div>
  );
}
