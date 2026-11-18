"use client";

import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, AdminApiError, type SensorInfo } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass, Modal, PageHeader } from "@/features/admin/ui";

interface Row {
  key: string;
  unit: string;
  name: string;
  symbol: string;
  minimum: string;
  maximum: string;
  existing: boolean;
}

const num = (t: string) => (t.trim() === "" ? null : Number(t.replace(",", ".")));
const emptyRow = (): Row => ({
  key: "",
  unit: "",
  name: "",
  symbol: "",
  minimum: "",
  maximum: "",
  existing: false,
});

export function SensorsClient() {
  const [sensors, setSensors] = useState<SensorInfo[]>();
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<SensorInfo | "new" | null>(null);
  const [notice, setNotice] = useState("");

  const load = useCallback(() => {
    adminGet<SensorInfo[]>("/admin/sensors")
      .then(setSensors)
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function run(action: () => Promise<unknown>) {
    setNotice("");
    try {
      await action();
      load();
    } catch (e) {
      setNotice(e instanceof AdminApiError ? e.message : "No fue posible completar la acción");
    }
  }

  if (error) return <ErrorState message={error} />;
  if (!sensors) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Catálogo de sensores">
        <Button onClick={() => setEditing("new")}>Nuevo sensor</Button>
      </PageHeader>
      {notice && (
        <p
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700"
        >
          {notice}
        </p>
      )}
      {sensors.length === 0 ? (
        <EmptyState message="El catálogo está vacío" />
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {sensors.map((s) => (
            <Card key={s.key}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-widest text-leaf">
                    {s.key}
                  </p>
                  <h2 className="mt-1 text-lg font-bold">{s.short_name}</h2>
                  <p className="text-sm text-slate-500">
                    {[s.manufacturer, s.model].filter(Boolean).join(" · ")}
                  </p>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
                  {s.active ? "Activo" : "Desactivado"}
                </span>
              </div>
              <ul className="mt-3 space-y-1 text-sm">
                {s.variables.map((v) => (
                  <li key={v.key} className="flex justify-between gap-3">
                    <span>
                      {v.name}{" "}
                      <span className="text-slate-400">
                        ({v.key}, {v.unit})
                      </span>
                    </span>
                    <span className="text-xs text-slate-400">
                      {v.minimum === null && v.maximum === null
                        ? "sin rango físico"
                        : `rango ${v.minimum ?? "—"} a ${v.maximum ?? "—"}`}
                    </span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-xs text-slate-400">
                {s.station_count} estación(es)
                {s.datasheet_url && (
                  <>
                    {" "}
                    ·{" "}
                    <a
                      className="underline"
                      href={s.datasheet_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Hoja de datos
                    </a>
                  </>
                )}
              </p>
              <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                <Button variant="ghost" onClick={() => setEditing(s)}>
                  Editar
                </Button>
                <Button
                  variant="ghost"
                  onClick={() =>
                    run(() => adminSend("PATCH", `/admin/sensors/${s.key}`, { active: !s.active }))
                  }
                >
                  {s.active ? "Desactivar" : "Activar"}
                </Button>
                <Button
                  variant="ghost"
                  className="text-red-600"
                  onClick={() => run(() => adminSend("DELETE", `/admin/sensors/${s.key}`))}
                >
                  Eliminar
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
      {editing && (
        <SensorDialog
          sensor={editing === "new" ? null : editing}
          onClose={() => setEditing(null)}
          onDone={() => {
            setEditing(null);
            load();
          }}
        />
      )}
    </div>
  );
}

function SensorDialog({
  sensor,
  onClose,
  onDone,
}: {
  sensor: SensorInfo | null;
  onClose: () => void;
  onDone: () => void;
}) {
  const [shortName, setShortName] = useState(sensor?.short_name ?? "");
  const [model, setModel] = useState(sensor?.model ?? "");
  const [manufacturer, setManufacturer] = useState(sensor?.manufacturer ?? "");
  const [datasheet, setDatasheet] = useState(sensor?.datasheet_url ?? "");
  const [key, setKey] = useState("");
  const [rows, setRows] = useState<Row[]>(
    sensor?.variables.map((v) => ({
      key: v.key,
      unit: v.unit,
      name: v.name,
      symbol: v.symbol,
      minimum: v.minimum === null ? "" : String(v.minimum),
      maximum: v.maximum === null ? "" : String(v.maximum),
      existing: true,
    })) ?? [emptyRow()],
  );
  const [removed, setRemoved] = useState<string[]>([]);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");

  const setRow = (i: number, patch: Partial<Row>) =>
    setRows(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  async function save() {
    setError("");
    setFields({});
    const variables = rows
      .filter((r) => r.key.trim())
      .map((r) => ({
        key: r.key.trim(),
        unit: r.unit.trim(),
        name: r.existing ? undefined : r.name || undefined,
        symbol: r.existing ? undefined : r.symbol || undefined,
        minimum: num(r.minimum),
        maximum: num(r.maximum),
      }));
    const common = {
      short_name: shortName,
      model,
      manufacturer: manufacturer || null,
      datasheet_url: datasheet || null,
    };
    try {
      if (sensor)
        await adminSend("PATCH", `/admin/sensors/${sensor.key}`, {
          ...common,
          variables,
          remove_variables: removed,
        });
      else await adminSend("POST", "/admin/sensors", { ...common, key: key || null, variables });
      onDone();
    } catch (e) {
      if (e instanceof AdminApiError) {
        setFields(e.fields);
        setError(Object.keys(e.fields).length ? "Revise los campos marcados" : e.message);
      }
    }
  }

  const small = `${inputClass} !mt-0`;
  return (
    <Modal title={sensor ? `Editar ${sensor.short_name}` : "Nuevo sensor"} onClose={onClose}>
      <div className="max-h-[70vh] space-y-3 overflow-y-auto pr-1">
        <Field label="Nombre corto" error={fields.short_name}>
          <input
            className={inputClass}
            value={shortName}
            onChange={(e) => setShortName(e.target.value)}
          />
        </Field>
        <Field label="Modelo" error={fields.model}>
          <input className={inputClass} value={model} onChange={(e) => setModel(e.target.value)} />
        </Field>
        <Field label="Fabricante (opcional)">
          <input
            className={inputClass}
            value={manufacturer}
            onChange={(e) => setManufacturer(e.target.value)}
          />
        </Field>
        <Field label="Hoja de datos (URL, opcional)" error={fields.datasheet_url}>
          <input
            className={inputClass}
            value={datasheet}
            onChange={(e) => setDatasheet(e.target.value)}
          />
        </Field>
        {!sensor && (
          <Field
            label="Clave (opcional)"
            error={fields.key}
            hint="Se deduce del nombre corto si se deja vacía"
          >
            <input className={inputClass} value={key} onChange={(e) => setKey(e.target.value)} />
          </Field>
        )}
        <fieldset>
          <legend className="text-sm font-medium text-slate-700">Variables</legend>
          {fields.variables && (
            <p role="alert" className="text-xs text-red-600">
              {fields.variables}
            </p>
          )}
          <div className="mt-2 space-y-3">
            {rows.map((r, i) => (
              <div
                key={i}
                className="grid grid-cols-2 gap-2 rounded-lg border border-slate-100 p-2"
              >
                <input
                  className={small}
                  placeholder="clave (pm25)"
                  aria-label="Clave de la variable"
                  disabled={r.existing}
                  value={r.key}
                  onChange={(e) => setRow(i, { key: e.target.value })}
                />
                <input
                  className={small}
                  placeholder="unidad (µg/m³)"
                  aria-label="Unidad"
                  value={r.unit}
                  onChange={(e) => setRow(i, { unit: e.target.value })}
                />
                {!r.existing && (
                  <>
                    <input
                      className={small}
                      placeholder="nombre"
                      aria-label="Nombre"
                      value={r.name}
                      onChange={(e) => setRow(i, { name: e.target.value })}
                    />
                    <input
                      className={small}
                      placeholder="símbolo"
                      aria-label="Símbolo"
                      value={r.symbol}
                      onChange={(e) => setRow(i, { symbol: e.target.value })}
                    />
                  </>
                )}
                <input
                  className={small}
                  placeholder="mínimo físico"
                  aria-label="Mínimo físico"
                  inputMode="decimal"
                  value={r.minimum}
                  onChange={(e) => setRow(i, { minimum: e.target.value })}
                />
                <input
                  className={small}
                  placeholder="máximo físico"
                  aria-label="Máximo físico"
                  inputMode="decimal"
                  value={r.maximum}
                  onChange={(e) => setRow(i, { maximum: e.target.value })}
                />
                <button
                  type="button"
                  className="col-span-2 text-left text-xs text-red-600 hover:underline"
                  onClick={() => {
                    if (r.existing) setRemoved([...removed, r.key]);
                    setRows(rows.filter((_, j) => j !== i));
                  }}
                >
                  Quitar variable
                </button>
              </div>
            ))}
          </div>
          <Button
            type="button"
            variant="ghost"
            className="mt-2"
            onClick={() => setRows([...rows, emptyRow()])}
          >
            Agregar variable
          </Button>
        </fieldset>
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
        <Button onClick={save}>Guardar</Button>
      </div>
    </Modal>
  );
}
