"use client";

import { useCallback, useEffect, useState } from "react";
import {
  adminGet,
  adminSend,
  AdminApiError,
  type AdminStation,
  type FormatInfo,
  type FormatTestResult,
  type FormatVersion,
} from "@/api/admin";
import { ChevronDown, History, Info, Pencil, Plus } from "lucide-react";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import {
  Button,
  ErrorText,
  Field,
  inputClass,
  Modal,
  PageHeader,
  tableClass,
  tdClass,
  thClass,
} from "@/features/admin/ui";
import { formatDateTime as formatDate } from "@/lib/utils";

type Dialog =
  | { kind: "create" }
  | { kind: "edit"; format: FormatInfo }
  | { kind: "history"; format: FormatInfo };

const pretty = (value: unknown) => JSON.stringify(value, null, 2);

export function FormatsClient() {
  const [formats, setFormats] = useState<FormatInfo[]>();
  const [stations, setStations] = useState<AdminStation[]>([]);
  const [error, setError] = useState("");
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [notice, setNotice] = useState("");

  const load = useCallback(() => {
    adminGet<FormatInfo[]>("/admin/formats")
      .then(setFormats)
      .catch((e: Error) => setError(e.message));
    adminGet<AdminStation[]>("/admin/stations")
      .then(setStations)
      .catch(() => undefined);
  }, []);
  useEffect(load, [load]);

  async function assign(station: AdminStation, value: string) {
    setNotice("");
    try {
      await adminSend("PUT", `/admin/stations/${station.id}/format`, {
        format_id: value === "" ? null : Number(value),
      });
      load();
    } catch (e) {
      setNotice(e instanceof AdminApiError ? e.message : "No fue posible asignar el formato");
    }
  }

  if (error) return <ErrorState message={error} />;
  if (!formats) return <LoadingState />;

  const formatOf = (code: string) => formats.find((f) => f.stations.includes(code))?.id ?? "";

  return (
    <div className="space-y-6">
      <PageHeader title="Formatos del mensaje MQTT">
        <Button onClick={() => setDialog({ kind: "create" })}>
          <Plus size={20} aria-hidden="true" />
          Crear formato
        </Button>
      </PageHeader>

      <p className="flex w-fit max-w-full items-start gap-3 rounded-xl bg-cream px-4 py-3 text-base leading-6 text-ink">
        <Info size={22} className="mt-px shrink-0" aria-hidden="true" />
        Por defecto, las estaciones usan el formato base del contrato.
      </p>

      {notice && <ErrorText>{notice}</ErrorText>}

      <Card className="p-4 md:p-6">
        <h2 className="text-xl font-bold leading-7 text-ink">Formatos propios</h2>
        <p className="mt-1 text-base leading-6 text-ink-soft">
          Un formato propio indica en qué parte del mensaje viene cada dato, para estaciones que no
          pueden enviar el formato base. Cada cambio se guarda como una versión nueva.
        </p>
        {formats.length === 0 ? (
          <div className="mt-4 rounded-xl bg-canvas px-4 py-6 text-center">
            <p className="text-lg font-bold leading-6 text-ink">Aún no hay formatos propios</p>
            <p className="text-sm leading-5 text-ink-soft">Cuando crees uno, aparecerá aquí.</p>
          </div>
        ) : (
          <ul className="mt-4 grid gap-4 lg:grid-cols-2">
            {formats.map((f) => (
              <li key={f.id} className="rounded-xl border border-line p-4">
                <h3 className="text-lg font-bold leading-6 text-ink">{f.name}</h3>
                <p className="text-base leading-6 text-ink-soft">
                  {f.description ?? "Sin descripción"}
                </p>
                <p className="mt-2 text-sm leading-5 text-ink-soft">
                  Versión {f.version} · Lo usan:{" "}
                  {f.stations.length ? f.stations.join(", ") : "ninguna estación"}
                </p>
                <div className="mt-4 flex flex-wrap gap-3">
                  <Button
                    variant="secondary"
                    onClick={() => setDialog({ kind: "edit", format: f })}
                  >
                    <Pencil size={20} aria-hidden="true" />
                    Editar y probar
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={() => setDialog({ kind: "history", format: f })}
                  >
                    <History size={20} aria-hidden="true" />
                    Historial
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card className="p-4 md:p-6">
        <h2 className="text-xl font-bold leading-7 text-ink">Formato de cada estación</h2>
        <table className={`${tableClass} mt-4 max-md:hidden`}>
          <thead>
            <tr>
              {["Estación", "ID", "Formato"].map((h) => (
                <th key={h} scope="col" className={thClass}>
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {stations.map((s) => (
              <tr key={s.id}>
                <td className={`${tdClass} font-bold`}>{s.name}</td>
                <td className={`${tdClass} text-ink-soft`}>{s.code}</td>
                <td className={`${tdClass} w-[320px]`}>
                  <FormatSelect
                    station={s}
                    formats={formats}
                    value={formatOf(s.code)}
                    onPick={assign}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <ul className="mt-4 divide-y divide-line border-t border-line md:hidden">
          {stations.map((s) => (
            <li key={s.id} className="space-y-2 py-3">
              <p className="text-base font-bold leading-6 text-ink">
                {s.name} <span className="font-normal text-ink-soft">({s.code})</span>
              </p>
              <FormatSelect
                station={s}
                formats={formats}
                value={formatOf(s.code)}
                onPick={assign}
              />
            </li>
          ))}
        </ul>
      </Card>

      {dialog?.kind === "create" && (
        <EditorDialog
          onClose={() => setDialog(null)}
          onDone={() => {
            setDialog(null);
            load();
          }}
        />
      )}
      {dialog?.kind === "edit" && (
        <EditorDialog
          format={dialog.format}
          onClose={() => setDialog(null)}
          onDone={() => {
            setDialog(null);
            load();
          }}
        />
      )}
      {dialog?.kind === "history" && (
        <HistoryDialog
          format={dialog.format}
          onClose={() => setDialog(null)}
          onDone={() => {
            setDialog(null);
            load();
          }}
        />
      )}
    </div>
  );
}

function FormatSelect({
  station,
  formats,
  value,
  onPick,
}: {
  station: AdminStation;
  formats: FormatInfo[];
  value: number | "";
  onPick: (station: AdminStation, value: string) => void;
}) {
  return (
    <span className="relative block">
      <select
        aria-label={`Formato de ${station.name}`}
        className={`${inputClass} appearance-none pr-10`}
        value={value}
        onChange={(e) => onPick(station, e.target.value)}
      >
        <option value="">Formato base del contrato</option>
        {formats.map((f) => (
          <option key={f.id} value={f.id}>
            {f.name}
          </option>
        ))}
      </select>
      <ChevronDown
        size={20}
        aria-hidden="true"
        className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2"
      />
    </span>
  );
}

function EditorDialog({
  format,
  onClose,
  onDone,
}: {
  format?: FormatInfo;
  onClose: () => void;
  onDone: () => void;
}) {
  const [name, setName] = useState(format?.name ?? "");
  const [description, setDescription] = useState(format?.description ?? "");
  const [text, setText] = useState(format ? pretty(format.definition) : "");
  const [sample, setSample] = useState("");
  const [result, setResult] = useState<FormatTestResult>();
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    if (format) return;
    adminGet<Record<string, unknown>>("/admin/formats/template")
      .then((t) => setText(pretty(t)))
      .catch(() => undefined);
  }, [format]);

  function parse(): Record<string, unknown> | null {
    try {
      return JSON.parse(text);
    } catch {
      setError("La definición no es un JSON válido");
      return null;
    }
  }

  async function test() {
    setError("");
    const definition = parse();
    if (!definition) return;
    try {
      setResult(
        await adminSend<FormatTestResult>("POST", "/admin/formats/test", { sample, definition }),
      );
    } catch (e) {
      setError(e instanceof AdminApiError ? e.message : "No fue posible probar el formato");
    }
  }

  async function save() {
    setError("");
    setFields({});
    const definition = parse();
    if (!definition) return;
    try {
      if (format) await adminSend("POST", `/admin/formats/${format.id}/versions`, { definition });
      else
        await adminSend("POST", "/admin/formats", {
          name,
          description: description || null,
          definition,
        });
      onDone();
    } catch (e) {
      if (e instanceof AdminApiError) {
        setFields(e.fields);
        setError(Object.keys(e.fields).length ? "Revise la definición" : e.message);
      }
    }
  }

  return (
    <Modal title={format ? `Editar ${format.name}` : "Crear formato"} onClose={onClose} wide>
      <div className="space-y-4">
        {!format && (
          <>
            <Field label="Nombre" error={fields.name}>
              <input
                className={inputClass}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </Field>
            <Field label="Descripción (opcional)">
              <input
                className={inputClass}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </Field>
          </>
        )}
        <Field
          label="Definición (JSON)"
          hint="Rutas con puntos y corchetes: a.b[0].c. Se parte de un formato equivalente al base."
        >
          <textarea
            className={`${inputClass} font-mono text-sm`}
            rows={10}
            spellCheck={false}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        </Field>
        {Object.entries(fields).map(([k, v]) => (
          <p key={k} role="alert" className="text-sm text-[#b91c1c]">
            {k}: {v}
          </p>
        ))}

        <Field label="Mensaje de ejemplo para probar" hint="Probar no guarda ninguna lectura">
          <textarea
            className={`${inputClass} font-mono text-sm`}
            rows={4}
            spellCheck={false}
            value={sample}
            onChange={(e) => setSample(e.target.value)}
          />
        </Field>
        <Button type="button" variant="ghost" disabled={!sample.trim()} onClick={test}>
          Probar
        </Button>
        {result && <TestResult result={result} />}
      </div>
      {error && (
        <p role="alert" className="mt-3 text-sm text-[#b91c1c]">
          {error}
        </p>
      )}
      <div className="mt-6 flex flex-wrap justify-end gap-3">
        <Button variant="ghost" onClick={onClose}>
          Cancelar
        </Button>
        <Button onClick={save}>{format ? "Guardar versión nueva" : "Crear formato"}</Button>
      </div>
    </Modal>
  );
}

function TestResult({ result }: { result: FormatTestResult }) {
  if (!result.valid_definition) {
    return (
      <div
        role="alert"
        className="rounded-xl border border-status-crit bg-surface p-3 text-sm text-[#b91c1c]"
      >
        <p className="font-semibold">La definición no es válida</p>
        {Object.entries(result.definition_errors).map(([k, v]) => (
          <p key={k}>
            {k}: {v}
          </p>
        ))}
      </div>
    );
  }
  const sections: [string, unknown[]][] = [
    ["Datos reconocidos", result.recognized],
    ["Datos que faltan", result.missing],
    ["Problemas", result.problems],
    ["No asignados a la estación", result.unassigned],
  ];
  return (
    <div className="space-y-2 rounded-xl border border-line bg-canvas p-3 text-sm">
      {result.sample_error && <p className="font-semibold text-[#b91c1c]">{result.sample_error}</p>}
      <p>
        Estación: {result.station?.found ? result.station.value : "no encontrada"}
        {result.station?.matches_station === false && " (no coincide con la estación indicada)"}
      </p>
      <p>
        Marca de tiempo:{" "}
        {!result.timestamp?.readable
          ? "no se pudo interpretar"
          : `${formatDate(result.timestamp.instant)} (hora de Colombia)${
              result.timestamp.within_tolerance_of_now
                ? ""
                : " · fuera de la tolerancia respecto a ahora"
            }`}
      </p>
      {sections.map(([title, items]) => (
        <details key={title} open={items.length > 0 && title !== "Datos reconocidos"}>
          <summary className="cursor-pointer font-semibold">
            {title} ({items.length})
          </summary>
          <pre className="mt-1 overflow-x-auto">{pretty(items)}</pre>
        </details>
      ))}
    </div>
  );
}

function HistoryDialog({
  format,
  onClose,
  onDone,
}: {
  format: FormatInfo;
  onClose: () => void;
  onDone: () => void;
}) {
  const [versions, setVersions] = useState<FormatVersion[]>();
  const [error, setError] = useState("");

  useEffect(() => {
    adminGet<FormatVersion[]>(`/admin/formats/${format.id}/versions`)
      .then(setVersions)
      .catch((e: Error) => setError(e.message));
  }, [format.id]);

  async function restore(n: number) {
    try {
      await adminSend("POST", `/admin/formats/${format.id}/versions/${n}/restore`);
      onDone();
    } catch (e) {
      setError(e instanceof AdminApiError ? e.message : "No fue posible restaurar");
    }
  }

  return (
    <Modal title={`Historial de ${format.name}`} onClose={onClose}>
      {!versions ? (
        <LoadingState />
      ) : (
        <ul className="divide-y divide-line text-base">
          {versions.map((v) => (
            <li key={v.number} className="flex items-center justify-between gap-3 py-2">
              <span>
                Versión {v.number} · {formatDate(v.valid_from)}{" "}
                {v.active && <strong className="text-brand-dark">· vigente</strong>}
              </span>
              {!v.active && (
                <Button
                  variant="ghost"

                  onClick={() => restore(v.number)}
                >
                  Restaurar
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      {error && (
        <p role="alert" className="mt-3 text-sm text-[#b91c1c]">
          {error}
        </p>
      )}
      <div className="mt-6 flex justify-end">
        <Button variant="ghost" onClick={onClose}>
          Cerrar
        </Button>
      </div>
    </Modal>
  );
}
