"use client";

import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, AdminApiError, type AdminStation } from "@/api/admin";
import { CircleAlert, CircleCheck } from "lucide-react";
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
    <div className="space-y-6">
      <PageHeader title="Configuración" />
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
      className={`flex items-center gap-2 text-sm leading-5 ${ok ? "text-ink" : "text-[#b91c1c]"}`}
    >
      {ok ? (
        <CircleCheck size={18} aria-hidden="true" />
      ) : (
        <CircleAlert size={18} aria-hidden="true" />
      )}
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
    <Card className="p-4 md:p-6">
      <h2 className="text-xl font-bold leading-7 text-ink">Parámetros del sistema</h2>
      <form onSubmit={save} className="mt-4 space-y-4">
        <div className="grid gap-5 md:grid-cols-2">
          {settings.map((s) => (
            <label key={s.key} className="block text-base font-bold leading-6 text-ink">
              <span className="mb-1.5 block">{s.label}</span>
              <input
                className={`${inputClass} font-normal`}
                type="number"
                min={s.minimum}
                max={s.maximum}
                value={draft[s.key] ?? ""}
                onChange={(e) => setDraft({ ...draft, [s.key]: e.target.value })}
              />
              <span className="mt-1 block text-sm font-normal leading-5 text-ink-soft">
                Entre {s.minimum} y {s.maximum}. Por defecto, {s.default}.
              </span>
              {fields[s.key] && (
                <span role="alert" className="block text-sm font-normal text-[#b91c1c]">
                  {fields[s.key]}
                </span>
              )}
            </label>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-3">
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
    <Card className="p-4 md:p-6">
      <h2 className="text-xl font-bold leading-7 text-ink">Umbrales de alerta</h2>
      <p className="mt-1 text-base leading-6 text-ink-soft">
        Se genera una alerta cuando el valor supera el umbral. Sin umbral, la variable no genera
        alertas de este tipo. Estos valores definen el color de las estaciones en el mapa: son una
        decisión de la plataforma, no una norma oficial.
      </p>
      <div className="mt-4 divide-y divide-line border-y border-line">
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
  const small = `${inputClass} mt-1 w-32 font-normal`;

  return (
    <div className="py-4">
      <div className="md:flex md:items-end md:gap-4">
        <h3 className="text-base font-bold leading-6 text-ink md:w-60 md:shrink-0 md:pb-2">
          {row.name} <span className="font-normal text-ink-soft">{row.unit}</span>
        </h3>
        <div className="mt-3 flex flex-wrap items-end gap-3 md:mt-0">
          <label className="text-sm font-bold leading-5 text-ink">
            Advertencia
            <input
              className={small}
              inputMode="decimal"
              value={warning}
              onChange={(e) => setWarning(e.target.value)}
            />
          </label>
          <label className="text-sm font-bold leading-5 text-ink">
            Crítico
            <input
              className={small}
              inputMode="decimal"
              value={critical}
              onChange={(e) => setCritical(e.target.value)}
            />
          </label>
          <Button
            variant="secondary"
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
      </div>

      {row.overrides.length > 0 && (
        <ul className="mt-3 space-y-1 text-base">
          {row.overrides.map((o) => (
            <li key={o.station_id} className="flex flex-wrap items-center gap-3">
              <span className="text-ink-soft">
                {o.station_code}: advertencia {o.warning}, crítico {o.critical}
              </span>
              <button
                className="min-h-8 text-sm text-[#b91c1c] underline"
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
        <summary className="inline-flex min-h-11 cursor-pointer items-center text-base text-brand-dark underline">
          Excepción para una estación
        </summary>
        <div className="mt-2 flex flex-wrap items-end gap-3">
          <label className="text-sm font-bold leading-5 text-ink">
            Estación
            <select
              className={`${inputClass} mt-1 w-56 font-normal`}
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
          <label className="text-sm font-bold leading-5 text-ink">
            Advertencia
            <input
              className={small}
              inputMode="decimal"
              value={oWarning}
              onChange={(e) => setOWarning(e.target.value)}
            />
          </label>
          <label className="text-sm font-bold leading-5 text-ink">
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
