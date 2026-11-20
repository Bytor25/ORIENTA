"use client";

import { useEffect, useMemo, useState } from "react";
import { adminGet, adminSend, AdminApiError, type AdminStation } from "@/api/admin";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass, PageHeader } from "@/features/admin/ui";
import { ModelCard } from "@/features/calibration/ModelCard";
import type { ModelInfo, Run, SeriesPayload } from "@/features/calibration/types";
import { formatDate } from "@/lib/utils";
import type { CatalogSensor } from "@/types/public";

const day = (offset: number) => {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  return d.toISOString().slice(0, 10);
};
const ACTIVE = ["Queued", "Training"];

/** Calibración de sensores (V-30): elegir variables y modelos, entrenar, comparar y descargar. */
export function CalibrationClient() {
  const [stations, setStations] = useState<AdminStation[]>();
  const [catalog, setCatalog] = useState<CatalogSensor[]>([]);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [loadError, setLoadError] = useState("");

  const [calStationSel, setCalStationSel] = useState("");
  const [calSensorSel, setCalSensorSel] = useState("");
  const [calVariableSel, setCalVariableSel] = useState("");
  const [refStationSel, setRefStationSel] = useState("");
  const [refSensorSel, setRefSensorSel] = useState("");
  const [aux, setAux] = useState<string[]>([]);
  const [chosen, setChosen] = useState<string[]>(["linear", "ann"]);
  const [from, setFrom] = useState(() => day(-14));
  const [to, setTo] = useState(() => day(0));
  const [includeCorrected, setIncludeCorrected] = useState(false);

  const [run, setRun] = useState<Run>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      adminGet<AdminStation[]>("/admin/stations", controller.signal),
      publicApi.catalog(controller.signal),
      adminGet<ModelInfo[]>("/admin/calibration/models", controller.signal),
    ])
      .then(([s, c, m]) => {
        setStations(s.filter((x) => x.state !== "Hidden" && x.state !== "Deleted"));
        setCatalog(c);
        setModels(m);
      })
      .catch((e: Error) => {
        if (e.name !== "AbortError") setLoadError(e.message);
      });
    return () => controller.abort();
  }, []);

  // Mientras la calibración está en curso, se consulta su avance.
  const runId = run?.id;
  const active = run ? ACTIVE.includes(run.state) : false;
  useEffect(() => {
    if (!runId || !active) return;
    const timer = setInterval(() => {
      adminGet<Run>(`/admin/calibration/runs/${runId}`)
        .then(setRun)
        .catch(() => undefined);
    }, 1500);
    return () => clearInterval(timer);
  }, [runId, active]);

  // Los resultados no se guardan: si hay alguno en pantalla, se avisa antes de salir (PCAL-13).
  const hasResult = run?.state === "Completed";
  useEffect(() => {
    if (!hasResult) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [hasResult]);

  const sensorName = useMemo(
    () => Object.fromEntries(catalog.map((s) => [s.key, s.name])),
    [catalog],
  );
  const variablesOf = (sensor: string) => catalog.find((s) => s.key === sensor)?.variables ?? [];

  const list = useMemo(() => stations ?? [], [stations]);
  const calStation = list.find((s) => s.code === calStationSel) ?? list[0];
  const calSensors = calStation?.sensors ?? [];
  // Por defecto, un sensor que mida PM2.5 (la variable prioritaria) si lo hay.
  const calSensor = calSensors.includes(calSensorSel)
    ? calSensorSel
    : (calSensors.find((k) => variablesOf(k).some((v) => v.key === "pm25")) ?? calSensors[0] ?? "");
  const calVariables = variablesOf(calSensor);
  const calVariable = calVariables.some((v) => v.key === calVariableSel)
    ? calVariableSel
    : (calVariables.find((v) => v.key === "pm25")?.key ?? calVariables[0]?.key ?? "");
  const variableInfo = calVariables.find((v) => v.key === calVariable);

  // La referencia mide la misma variable (misma magnitud y unidad).
  const refStationOptions = list.filter((s) =>
    s.sensors.some((k) => variablesOf(k).some((v) => v.key === calVariable)),
  );
  const refStation =
    refStationOptions.find((s) => s.code === refStationSel) ?? refStationOptions[0];
  const refSensors = (refStation?.sensors ?? []).filter(
    (k) =>
      variablesOf(k).some((v) => v.key === calVariable) &&
      !(refStation?.code === calStation?.code && k === calSensor),
  );
  const refSensor = refSensors.includes(refSensorSel) ? refSensorSel : (refSensors[0] ?? "");

  // Variables auxiliares: las que mide la propia estación a calibrar, menos la que se calibra.
  const auxOptions = calSensors.flatMap((sensor) =>
    variablesOf(sensor)
      .filter((v) => !(sensor === calSensor && v.key === calVariable))
      .map((v) => ({ id: `${sensor}:${v.key}`, sensor, variable: v })),
  );
  const auxChosen = aux.filter((id) => auxOptions.some((o) => o.id === id));

  const ready =
    !!calStation &&
    !!calSensor &&
    !!calVariable &&
    !!refStation &&
    !!refSensor &&
    chosen.length > 0 &&
    !!from &&
    !!to &&
    from <= to &&
    !active &&
    !busy;

  async function start(e: React.FormEvent) {
    e.preventDefault();
    if (!ready || !calStation || !refStation) return;
    setBusy(true);
    setError("");
    setRun(undefined);
    const series = (station: string, sensor: string, variable: string): SeriesPayload => ({
      station,
      sensor,
      variable,
    });
    try {
      const end = new Date(`${to}T00:00:00Z`);
      end.setUTCDate(end.getUTCDate() + 1); // el día final se incluye completo
      setRun(
        await adminSend<Run>("POST", "/admin/calibration/runs", {
          calibrate: series(calStation.code, calSensor, calVariable),
          reference: series(refStation.code, refSensor, calVariable),
          auxiliaries: auxChosen.map((id) => {
            const [sensor, variable] = id.split(":");
            return series(calStation.code, sensor, variable);
          }),
          models: chosen,
          start: `${from}T00:00:00Z`,
          end: end.toISOString(),
          include_corrected: includeCorrected,
        }),
      );
    } catch (err) {
      setError(
        err instanceof AdminApiError ? err.message : "No fue posible iniciar la calibración",
      );
    } finally {
      setBusy(false);
    }
  }

  async function cancel() {
    if (!run) return;
    try {
      setRun(await adminSend<Run>("POST", `/admin/calibration/runs/${run.id}/cancel`));
    } catch {
      setError("No fue posible cancelar");
    }
  }

  if (loadError) return <ErrorState message={loadError} />;
  if (!stations) return <LoadingState />;

  const toggle = (list: string[], key: string, set: (v: string[]) => void) =>
    set(list.includes(key) ? list.filter((k) => k !== key) : [...list, key]);
  const result = run?.result;
  const unit = variableInfo?.unit ?? "";
  const varName = variableInfo?.name ?? calVariable;

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ANALÍTICA" title="Calibración de sensores" />
      <p className="max-w-3xl text-sm text-slate-600">
        Compare modelos que corrijan la lectura de un sensor de bajo costo con la de otra estación
        registrada. Los modelos no se aplican a los datos de la plataforma y{" "}
        <strong>los resultados no se guardan</strong>: descargue el modelo que elija antes de salir.
      </p>

      <Card>
        <form onSubmit={start} className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-2">
            <fieldset className="space-y-3">
              <legend className="text-sm font-bold text-slate-800">1. Qué se calibra</legend>
              <Field label="Estación">
                <select
                  className={inputClass}
                  value={calStation?.code ?? ""}
                  onChange={(e) => setCalStationSel(e.target.value)}
                >
                  {list.map((s) => (
                    <option key={s.code} value={s.code}>
                      {s.name} ({s.code})
                    </option>
                  ))}
                </select>
              </Field>
              <div className="grid gap-3 sm:grid-cols-2">
                <Field label="Sensor">
                  <select
                    className={inputClass}
                    value={calSensor}
                    onChange={(e) => setCalSensorSel(e.target.value)}
                  >
                    {calSensors.map((k) => (
                      <option key={k} value={k}>
                        {sensorName[k] ?? k}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Variable">
                  <select
                    className={inputClass}
                    value={calVariable}
                    onChange={(e) => setCalVariableSel(e.target.value)}
                  >
                    {calVariables.map((v) => (
                      <option key={v.key} value={v.key}>
                        {v.name} ({v.unit})
                      </option>
                    ))}
                  </select>
                </Field>
              </div>
            </fieldset>

            <fieldset className="space-y-3">
              <legend className="text-sm font-bold text-slate-800">2. Referencia</legend>
              <Field
                label="Estación de referencia"
                hint="Mide la misma variable; no tiene que estar en el mismo lugar"
              >
                <select
                  className={inputClass}
                  value={refStation?.code ?? ""}
                  onChange={(e) => setRefStationSel(e.target.value)}
                >
                  {refStationOptions.map((s) => (
                    <option key={s.code} value={s.code}>
                      {s.name} ({s.code})
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Sensor de referencia">
                <select
                  className={inputClass}
                  value={refSensor}
                  onChange={(e) => setRefSensorSel(e.target.value)}
                >
                  {refSensors.length === 0 && <option value="">Ninguno disponible</option>}
                  {refSensors.map((k) => (
                    <option key={k} value={k}>
                      {sensorName[k] ?? k}
                    </option>
                  ))}
                </select>
              </Field>
            </fieldset>
          </div>

          <fieldset>
            <legend className="text-sm font-bold text-slate-800">
              3. Variables auxiliares <span className="font-normal text-slate-500">(opcional)</span>
            </legend>
            <p className="mt-1 text-xs text-slate-500">
              Otras mediciones de la estación a calibrar que ayudan a corregir el error, como la
              humedad.
            </p>
            <div className="mt-2 flex flex-wrap gap-x-5 gap-y-2">
              {auxOptions.map((o) => (
                <label key={o.id} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={auxChosen.includes(o.id)}
                    onChange={() => toggle(auxChosen, o.id, setAux)}
                  />
                  {sensorName[o.sensor] ?? o.sensor} · {o.variable.name}
                </label>
              ))}
              {auxOptions.length === 0 && (
                <span className="text-sm text-slate-400">
                  Esta estación no tiene otras variables.
                </span>
              )}
            </div>
          </fieldset>

          <fieldset>
            <legend className="text-sm font-bold text-slate-800">4. Modelos</legend>
            <div className="mt-2 grid gap-2 sm:grid-cols-2">
              {models.map((m) => (
                <label
                  key={m.key}
                  className="flex items-start gap-2 rounded-xl border border-slate-200 p-3 text-sm"
                >
                  <input
                    type="checkbox"
                    className="mt-0.5"
                    checked={chosen.includes(m.key)}
                    onChange={() => toggle(chosen, m.key, setChosen)}
                  />
                  <span>
                    <span className="font-semibold">{m.label}</span>
                    <span className="block text-xs text-slate-500">{m.description}</span>
                  </span>
                </label>
              ))}
            </div>
          </fieldset>

          <fieldset className="grid gap-3 sm:grid-cols-3">
            <legend className="text-sm font-bold text-slate-800">5. Periodo de datos</legend>
            <Field label="Desde">
              <input
                className={inputClass}
                type="date"
                value={from}
                max={to}
                onChange={(e) => setFrom(e.target.value)}
              />
            </Field>
            <Field label="Hasta (incluido)">
              <input
                className={inputClass}
                type="date"
                value={to}
                min={from}
                onChange={(e) => setTo(e.target.value)}
              />
            </Field>
            <label className="flex items-end gap-2 pb-2 text-sm">
              <input
                type="checkbox"
                checked={includeCorrected}
                onChange={(e) => setIncludeCorrected(e.target.checked)}
              />
              Incluir lecturas con hora corregida
            </label>
          </fieldset>
          <p className="text-xs text-slate-500">
            Se promedian las lecturas por minuto y solo se usan los minutos con datos de todas las
            variables. El primer 70 % del tiempo entrena y el 30 % final prueba; los resultados se
            calculan sobre la prueba.
          </p>

          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <Button type="submit" disabled={!ready}>
            {busy ? "Iniciando…" : "Calibrar"}
          </Button>
        </form>
      </Card>

      {run && active && (
        <Card className="space-y-3" role="status">
          <div className="flex items-center justify-between gap-3">
            <p className="text-sm font-semibold">
              {run.state === "Queued" ? "En cola" : run.message}
            </p>
            <Button type="button" variant="ghost" onClick={cancel} disabled={!run.can_cancel}>
              Cancelar
            </Button>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-slate-100">
            <div className="h-full bg-leaf transition-all" style={{ width: `${run.progress}%` }} />
          </div>
        </Card>
      )}
      {run?.state === "Error" && (
        <p
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700"
        >
          {run.error}
        </p>
      )}
      {run?.state === "Canceled" && (
        <p className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
          La calibración se canceló.
        </p>
      )}

      {run && result && (
        <section className="space-y-5" aria-label="Resultados de la calibración">
          {result.warnings.map((w) => (
            <p
              key={w}
              className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
            >
              {w}
            </p>
          ))}
          <Card className="text-sm text-slate-600">
            <p>
              <strong>{result.aligned_minutes.toLocaleString("es-CO")}</strong> minutos comparables:{" "}
              {result.train_minutes.toLocaleString("es-CO")} para entrenar (
              {formatDate(result.train_start, true)} a {formatDate(result.train_end, true)}) y{" "}
              {result.test_minutes.toLocaleString("es-CO")} para probar (
              {formatDate(result.test_start, true)} a {formatDate(result.test_end, true)}). Semilla{" "}
              {result.seed}.
            </p>
            {Object.values(result.excluded_corrected).some((n) => n > 0) && (
              <p className="mt-1">
                Se excluyeron lecturas con hora corregida:{" "}
                {Object.entries(result.excluded_corrected)
                  .filter(([, n]) => n > 0)
                  .map(([k, n]) => `${k === "x" ? "sensor" : k === "ref" ? "referencia" : k}: ${n}`)
                  .join(", ")}
                .
              </p>
            )}
          </Card>
          <div className="grid gap-5 xl:grid-cols-2">
            {result.models.map((m) => (
              <ModelCard key={m.key} runId={run.id} model={m} unit={unit} variable={varName} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
