"use client";

import { useCallback, useEffect, useState } from "react";
import { adminGet, adminSend, AdminApiError, type SensorInfo } from "@/api/admin";
import { Check, Pause, Pencil, Plus, Power, Trash2 } from "lucide-react";
import { Card } from "@/components/ui/card";
import { StatusPill } from "@/components/ui/status-pill";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import {
  Button,
  ErrorText,
  Field,
  inputClass,
  Modal,
  ModalActions,
  PageHeader,
  tableClass,
  tdClass,
  thClass,
} from "@/features/admin/ui";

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
      <PageHeader title="Catálogo de sensores">
        <Button onClick={() => setEditing("new")}>
          <Plus size={20} aria-hidden="true" />
          Crear sensor
        </Button>
      </PageHeader>
      {notice && <ErrorText>{notice}</ErrorText>}
      {sensors.length === 0 ? (
        <EmptyState title="El catálogo está vacío" message="Crea el primer sensor." />
      ) : (
        <div className="grid items-start gap-5 lg:grid-cols-2">
          {sensors.map((s) => (
            <Card key={s.key} className="p-4 md:p-6">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <h2 className="text-xl font-bold leading-7 text-ink">{s.short_name}</h2>
                  <p className="text-base leading-6 text-ink-soft">
                    {[s.manufacturer, s.model].filter(Boolean).join(" · ")}
                  </p>
                </div>
                {s.active ? (
                  <StatusPill tone="ok" icon={Check} label="Activo" />
                ) : (
                  <StatusPill tone="inactive" icon={Pause} label="Desactivado" />
                )}
              </div>
              <div className="mt-4 overflow-x-auto">
                <table className={tableClass}>
                  <thead>
                    <tr>
                      {["Variable", "Clave", "Unidad", "Rango físico"].map((h) => (
                        <th key={h} scope="col" className={thClass}>
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {s.variables.map((v) => (
                      <tr key={v.key}>
                        <td className={tdClass}>{v.name}</td>
                        <td className={tdClass}>{v.key}</td>
                        <td className={tdClass}>{v.unit}</td>
                        <td className={tdClass}>
                          {v.minimum === null && v.maximum === null
                            ? "Sin definir"
                            : `${v.minimum ?? "—"} a ${v.maximum ?? "—"}`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="mt-3 text-base leading-6 text-ink-soft">
                En uso en {s.station_count} {s.station_count === 1 ? "estación" : "estaciones"}
                {s.datasheet_url && (
                  <>
                    {" · "}
                    <a
                      className="text-brand-dark underline"
                      href={s.datasheet_url}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Hoja de datos
                    </a>
                  </>
                )}
              </p>
              <div className="mt-4 flex flex-wrap gap-3">
                <Button variant="secondary" onClick={() => setEditing(s)}>
                  <Pencil size={20} aria-hidden="true" />
                  Editar
                </Button>
                <Button
                  variant="secondary"
                  onClick={() =>
                    run(() => adminSend("PATCH", `/admin/sensors/${s.key}`, { active: !s.active }))
                  }
                >
                  <Power size={20} aria-hidden="true" />
                  {s.active ? "Desactivar" : "Activar"}
                </Button>
                <Button
                  variant="dangerOutline"
                  onClick={() => run(() => adminSend("DELETE", `/admin/sensors/${s.key}`))}
                >
                  <Trash2 size={20} aria-hidden="true" />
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

  const small = inputClass;
  return (
    <Modal title={sensor ? `Editar ${sensor.short_name}` : "Crear sensor"} onClose={onClose} wide>
      <div className="space-y-4">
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
          <legend className="mb-1 text-base font-bold leading-6 text-ink">Variables</legend>
          {fields.variables && (
            <p role="alert" className="text-xs text-[#b91c1c]">
              {fields.variables}
            </p>
          )}
          <div className="mt-2 space-y-3">
            {rows.map((r, i) => (
              <div
                key={i}
                className="grid grid-cols-1 gap-3 rounded-xl border border-line p-3 sm:grid-cols-2"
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
                  className="min-h-11 text-left text-base text-[#b91c1c] underline sm:col-span-2"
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
            variant="secondary"
            className="mt-3"
            onClick={() => setRows([...rows, emptyRow()])}
          >
            Agregar variable
          </Button>
        </fieldset>
      </div>
      {error && (
        <div className="mt-4">
          <ErrorText>{error}</ErrorText>
        </div>
      )}
      <ModalActions>
        <Button variant="secondary" onClick={onClose}>
          Cancelar
        </Button>
        <Button onClick={save}>Guardar</Button>
      </ModalActions>
    </Modal>
  );
}
