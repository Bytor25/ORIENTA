"use client";

import { useEffect, useMemo, useState } from "react";
import { adminGet, adminSend, AdminApiError, type AdminStation } from "@/api/admin";
import { publicApi } from "@/api/services/public";
import { Info } from "lucide-react";
import { Card } from "@/components/ui/card";
import { ChoiceChip, SelectField } from "@/components/ui/form";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { Button, ErrorText, Field, inputClass, PageHeader } from "@/features/admin/ui";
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
      <PageHeader title="Calibración de sensores" />
      <p className="flex items-start gap-3 rounded-xl bg-cream px-4 py-3 text-base leading-6 text-ink">
        <Info size={22} className="mt-px shrink-0" aria-hidden="true" />
        Los resultados no se guardan: descarga el modelo que elijas antes de salir.
      </p>

      <Card className="p-4 md:p-6">
        <h2 className="text-xl font-bold leading-7 text-ink">Configura la calibración</h2>
        <p className="mt-1 max-w-4xl text-base leading-6 text-ink-soft">
          Compara modelos que corrijan la lectura de un sensor de bajo costo con la de otra estación
          registrada. Los modelos no se aplican a los datos de la plataforma.
        </p>
        <form onSubmit={start} className="mt-6 space-y-8">
          <div className="grid gap-8 lg:grid-cols-2">
            <fieldset className="space-y-4">
              <legend className="mb-3 text-lg font-bold leading-6 text-ink">
                1. Qué se calibra
              </legend>
              <SelectField
                label="Estación"
                value={calStation?.code ?? ""}
                onChange={(e) => setCalStationSel(e.target.value)}
              >
                {list.map((s) => (
                  <option key={s.code} value={s.code}>
                    {s.name} ({s.code})
                  </option>
                ))}
              </SelectField>
              <div className="grid gap-4 sm:grid-cols-2">
                <SelectField
                  label="Sensor"
                  value={calSensor}
                  onChange={(e) => setCalSensorSel(e.target.value)}
                >
                  {calSensors.map((k) => (
                    <option key={k} value={k}>
                      {sensorName[k] ?? k}
                    </option>
                  ))}
                </SelectField>
                <SelectField
                  label="Variable"
                  value={calVariable}
                  onChange={(e) => setCalVariableSel(e.target.value)}
                >
                  {calVariables.map((v) => (
                    <option key={v.key} value={v.key}>
                      {v.name} ({v.unit})
                    </option>
                  ))}
                </SelectField>
              </div>
            </fieldset>

            <fieldset className="space-y-4">
              <legend className="mb-3 text-lg font-bold leading-6 text-ink">2. Referencia</legend>
              <SelectField
                label="Estación de referencia"
                value={refStation?.code ?? ""}
                onChange={(e) => setRefStationSel(e.target.value)}
              >
                {refStationOptions.map((s) => (
                  <option key={s.code} value={s.code}>
                    {s.name} ({s.code})
                  </option>
                ))}
              </SelectField>
              <div>
                <SelectField
                  label="Sensor de referencia"
                  value={refSensor}
                  onChange={(e) => setRefSensorSel(e.target.value)}
                >
                  {refSensors.length === 0 && <option value="">Ninguno disponible</option>}
                  {refSensors.map((k) => (
                    <option key={k} value={k}>
                      {sensorName[k] ?? k}
                    </option>
                  ))}
                </SelectField>
                <p className="mt-1 text-sm leading-5 text-ink-soft">
                  Mide la misma variable; no tiene que estar en el mismo lugar.
                </p>
              </div>
            </fieldset>
          </div>

          <fieldset>
            <legend className="text-lg font-bold leading-6 text-ink">
              3. Variables auxiliares <span className="font-normal text-ink-soft">(opcional)</span>
            </legend>
            <p className="mt-1 text-sm leading-5 text-ink-soft">
              Otras mediciones de la estación a calibrar que ayudan a corregir el error, como la
              humedad.
            </p>
            <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
              {auxOptions.map((o) => (
                <ChoiceChip
                  key={o.id}
                  type="checkbox"
                  checked={auxChosen.includes(o.id)}
                  onChange={() => toggle(auxChosen, o.id, setAux)}
                >
                  {sensorName[o.sensor] ?? o.sensor} · {o.variable.name}
                </ChoiceChip>
              ))}
              {auxOptions.length === 0 && (
                <span className="text-base text-ink-soft">
                  Esta estación no tiene otras variables.
                </span>
              )}
            </div>
          </fieldset>

          <fieldset>
            <legend className="text-lg font-bold leading-6 text-ink">4. Modelos</legend>
            <div className="mt-3 grid gap-2 md:grid-cols-2">
              {models.map((m) => (
                <ChoiceChip
                  key={m.key}
                  type="checkbox"
                  className="items-start py-3"
                  checked={chosen.includes(m.key)}
                  onChange={() => toggle(chosen, m.key, setChosen)}
                >
                  <span>
                    <span className="block font-bold">{m.label}</span>
                    <span className="block text-sm leading-5 text-ink-soft">{m.description}</span>
                  </span>
                </ChoiceChip>
              ))}
            </div>
          </fieldset>

          <fieldset>
            <legend className="text-lg font-bold leading-6 text-ink">5. Periodo de datos</legend>
            <div className="mt-3 grid gap-4 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1fr]">
              <Field label="Fecha inicial">
                <input
                  className={inputClass}
                  type="date"
                  value={from}
                  max={to}
                  onChange={(e) => setFrom(e.target.value)}
                />
              </Field>
              <Field label="Fecha final (incluida)">
                <input
                  className={inputClass}
                  type="date"
                  value={to}
                  min={from}
                  onChange={(e) => setTo(e.target.value)}
                />
              </Field>
              <ChoiceChip
                type="checkbox"
                className="self-end"
                checked={includeCorrected}
                onChange={(e) => setIncludeCorrected(e.target.checked)}
              >
                Incluir lecturas con hora corregida
              </ChoiceChip>
            </div>
            <p className="mt-3 text-sm leading-5 text-ink-soft">
              Se promedian las lecturas por minuto y solo se usan los minutos con datos de todas las
              variables. El primer 70 % del tiempo entrena y el 30 % final prueba; los resultados se
              calculan sobre la prueba.
            </p>
          </fieldset>

          {error && <ErrorText>{error}</ErrorText>}
          <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl bg-tint p-4 md:p-5">
            <div>
              <h3 className="text-lg font-bold leading-6 text-ink">Se va a calibrar</h3>
              <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-6 gap-y-1 text-sm leading-5">
                {[
                  [
                    "Sensor",
                    `${calStation?.name ?? "—"} · ${sensorName[calSensor] ?? calSensor} · ${varName}`,
                  ],
                  [
                    "Referencia",
                    `${refStation?.name ?? "—"} · ${sensorName[refSensor] ?? (refSensor || "—")} · ${varName}`,
                  ],
                  [
                    "Auxiliares",
                    auxChosen.length
                      ? auxChosen
                          .map((id) => {
                            const o = auxOptions.find((x) => x.id === id);
                            return o
                              ? `${sensorName[o.sensor] ?? o.sensor} · ${o.variable.name}`
                              : id;
                          })
                          .join(", ")
                      : "Ninguna",
                  ],
                  [
                    "Modelos",
                    chosen.map((k) => models.find((m) => m.key === k)?.label ?? k).join(", ") ||
                      "Ninguno",
                  ],
                  ["Periodo", `${from} a ${to}`],
                ].map(([k, v]) => (
                  <div key={k} className="contents">
                    <dt className="text-ink-soft">{k}</dt>
                    <dd className="text-ink">{v}</dd>
                  </div>
                ))}
              </dl>
            </div>
            <Button type="submit" disabled={!ready}>
              {busy ? "Iniciando…" : "Calibrar"}
            </Button>
          </div>
        </form>
      </Card>

      {run && active && (
        <Card className="space-y-3" role="status">
          <div className="flex items-center justify-between gap-3">
            <p className="text-base font-bold">
              {run.state === "Queued" ? "En cola" : run.message}
            </p>
            <Button type="button" variant="secondary" onClick={cancel} disabled={!run.can_cancel}>
              Cancelar
            </Button>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-canvas">
            <div
              className="h-full bg-brand-dark transition-all"
              style={{ width: `${run.progress}%` }}
            />
          </div>
        </Card>
      )}
      {run?.state === "Error" && (
        <p
          role="alert"
          className="rounded-xl border border-status-crit bg-surface px-4 py-3 text-base text-[#b91c1c]"
        >
          {run.error}
        </p>
      )}
      {run?.state === "Canceled" && (
        <p className="rounded-xl bg-canvas px-4 py-3 text-base text-ink-soft">
          La calibración se canceló.
        </p>
      )}

      {run && result && (
        <section className="space-y-5" aria-label="Resultados de la calibración">
          {result.warnings.map((w) => (
            <p key={w} className="rounded-xl bg-cream px-4 py-3 text-base text-ink">
              {w}
            </p>
          ))}
          <Card className="p-4 text-base leading-6 text-ink-soft md:p-6">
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
