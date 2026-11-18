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
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass, Modal, PageHeader } from "@/features/admin/ui";
import { formatDate } from "@/lib/utils";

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
    <div className="space-y-8">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Formatos del mensaje MQTT">
        <Button onClick={() => setDialog({ kind: "create" })}>Nuevo formato</Button>
      </PageHeader>

      <p className="max-w-3xl text-sm text-slate-500">
        Por defecto las estaciones usan el formato base del contrato. Un formato propio indica en
        qué parte del mensaje viene cada dato, para estaciones que no pueden enviar el formato base.
        Cada cambio se guarda como una versión nueva.
      </p>

      {notice && (
        <p
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700"
        >
          {notice}
        </p>
      )}

      <section className="grid gap-4 lg:grid-cols-2">
        {formats.length === 0 && (
          <p className="text-sm text-slate-400">Aún no hay formatos propios.</p>
        )}
        {formats.map((f) => (
          <Card key={f.id}>
            <h2 className="text-lg font-bold">{f.name}</h2>
            <p className="text-sm text-slate-500">{f.description ?? "Sin descripción"}</p>
            <p className="mt-2 text-xs text-slate-400">
              Versión {f.version} · Lo usan:{" "}
              {f.stations.length ? f.stations.join(", ") : "ninguna estación"}
            </p>
            <div className="mt-4 flex gap-2 border-t border-slate-100 pt-4">
              <Button variant="ghost" onClick={() => setDialog({ kind: "edit", format: f })}>
                Editar y probar
              </Button>
              <Button variant="ghost" onClick={() => setDialog({ kind: "history", format: f })}>
                Historial
              </Button>
            </div>
          </Card>
        ))}
      </section>

      <Card>
        <h2 className="text-lg font-bold">Formato de cada estación</h2>
        <ul className="mt-3 divide-y divide-slate-100">
          {stations.map((s) => (
            <li
              key={s.id}
              className="flex flex-wrap items-center justify-between gap-3 py-2 text-sm"
            >
              <span>
                {s.name} <span className="text-slate-400">({s.code})</span>
              </span>
              <select
                aria-label={`Formato de ${s.name}`}
                className="rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-sm"
                value={formatOf(s.code)}
                onChange={(e) => assign(s, e.target.value)}
              >
                <option value="">Formato base del contrato</option>
                {formats.map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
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
    <Modal title={format ? `Editar ${format.name}` : "Nuevo formato"} onClose={onClose}>
      <div className="max-h-[72vh] space-y-3 overflow-y-auto pr-1">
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
            className={`${inputClass} font-mono text-xs`}
            rows={10}
            spellCheck={false}
            value={text}
            onChange={(e) => setText(e.target.value)}
          />
        </Field>
        {Object.entries(fields).map(([k, v]) => (
          <p key={k} role="alert" className="text-xs text-red-600">
            {k}: {v}
          </p>
        ))}

        <Field label="Mensaje de ejemplo para probar" hint="Probar no guarda ninguna lectura">
          <textarea
            className={`${inputClass} font-mono text-xs`}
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
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-4 flex justify-end gap-2">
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
        className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-700"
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
    <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
      {result.sample_error && <p className="font-semibold text-red-700">{result.sample_error}</p>}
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
        <ul className="max-h-[60vh] divide-y divide-slate-100 overflow-y-auto text-sm">
          {versions.map((v) => (
            <li key={v.number} className="flex items-center justify-between gap-3 py-2">
              <span>
                Versión {v.number} · {formatDate(v.valid_from)}{" "}
                {v.active && <strong className="text-leaf">· vigente</strong>}
              </span>
              {!v.active && (
                <Button
                  variant="ghost"
                  className="px-3 py-1 text-xs"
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
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-4 flex justify-end">
        <Button variant="ghost" onClick={onClose}>
          Cerrar
        </Button>
      </div>
    </Modal>
  );
}
