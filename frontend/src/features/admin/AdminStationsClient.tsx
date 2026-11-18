"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Eye, EyeOff, KeyRound, Pencil, Power, Trash2 } from "lucide-react";
import {
  adminGet,
  adminSend,
  AdminApiError,
  type AdminStation,
  type Credentials,
} from "@/api/admin";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass, Modal, PageHeader } from "@/features/admin/ui";
import { publicApi } from "@/api/services/public";
import { formatDate } from "@/lib/utils";

const stateLabels: Record<string, string> = {
  NoData: "Sin datos",
  Active: "Activa",
  Warning: "Con advertencia",
  Error: "Con error",
  Inactive: "Deshabilitada",
  Hidden: "Oculta",
};

type Dialog =
  | { kind: "disable"; station: AdminStation }
  | { kind: "delete"; station: AdminStation }
  | { kind: "credentials"; station: AdminStation };

export function AdminStationsClient() {
  const [stations, setStations] = useState<AdminStation[]>();
  const [error, setError] = useState("");
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [notice, setNotice] = useState("");
  const [names, setNames] = useState<Record<string, string>>({});

  const load = useCallback(() => {
    adminGet<AdminStation[]>("/admin/stations")
      .then(setStations)
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);
  useEffect(() => {
    publicApi
      .catalog()
      .then((c) => setNames(Object.fromEntries(c.map((s) => [s.key, s.name]))))
      .catch(() => undefined);
  }, []);

  async function act(station: AdminStation) {
    setNotice("");
    try {
      if (station.action_label === "Deshabilitar") return setDialog({ kind: "disable", station });
      const path = station.action_label === "Mostrar" ? "show" : "enable";
      await adminSend("POST", `/admin/stations/${station.id}/${path}`);
      load();
    } catch (e) {
      setNotice(e instanceof AdminApiError ? e.message : "No fue posible completar la acción");
    }
  }

  if (error) return <ErrorState message={error} />;
  if (!stations) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Gestión de estaciones">
        <Link href="/admin/stations/deleted">
          <Button variant="ghost">Estaciones eliminadas</Button>
        </Link>
        <Link href="/admin/stations/new">
          <Button>Nueva estación</Button>
        </Link>
      </PageHeader>

      {notice && (
        <p
          role="alert"
          className="rounded-xl border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700"
        >
          {notice}
        </p>
      )}

      {stations.length === 0 ? (
        <EmptyState message="Aún no hay estaciones registradas" />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {stations.map((s) => (
            <Card key={s.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-widest text-leaf">
                    {s.code}
                  </p>
                  <h2 className="mt-1 text-lg font-bold">{s.name}</h2>
                </div>
                <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">
                  {s.state === "Hidden" ? "Oculta" : (stateLabels[s.state] ?? s.state)}
                </span>
              </div>
              <p className="mt-3 text-sm text-slate-500">
                {s.address ?? "Sin dirección registrada"}
              </p>
              <p className="mt-2 text-xs text-slate-400">
                Sensores: {s.sensors.map((k) => names[k] ?? k).join(", ") || "ninguno"} · Último
                envío: {formatDate(s.last_message_at, true)}
              </p>
              <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
                <Link href={`/admin/stations/${s.id}`}>
                  <Button variant="ghost" aria-label={`Editar ${s.name}`}>
                    <Pencil size={14} className="mr-1 inline" />
                    Editar
                  </Button>
                </Link>
                {s.action_label && (
                  <Button variant="ghost" onClick={() => act(s)}>
                    {s.action_label === "Mostrar" ? (
                      <Eye size={14} className="mr-1 inline" />
                    ) : (
                      <Power size={14} className="mr-1 inline" />
                    )}
                    {s.action_label}
                  </Button>
                )}
                <Button
                  variant="ghost"
                  onClick={() => setDialog({ kind: "credentials", station: s })}
                >
                  <KeyRound size={14} className="mr-1 inline" />
                  Credenciales
                </Button>
                <Button
                  variant="ghost"
                  className="text-red-600"
                  onClick={() => setDialog({ kind: "delete", station: s })}
                >
                  <Trash2 size={14} className="mr-1 inline" />
                  Eliminar
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {dialog?.kind === "disable" && (
        <DisableDialog
          station={dialog.station}
          onClose={() => setDialog(null)}
          onDone={() => {
            setDialog(null);
            load();
          }}
        />
      )}
      {dialog?.kind === "credentials" && (
        <CredentialsDialog station={dialog.station} onClose={() => setDialog(null)} />
      )}
      {dialog?.kind === "delete" && (
        <DeleteDialog
          station={dialog.station}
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

/** Regenerar credenciales (V-28): exige la contraseña; las anteriores dejan de funcionar al instante. */
function CredentialsDialog({ station, onClose }: { station: AdminStation; onClose: () => void }) {
  const [password, setPassword] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [creds, setCreds] = useState<Credentials>();

  async function confirm() {
    setError("");
    setFields({});
    try {
      setCreds(
        await adminSend<Credentials>(
          "POST",
          `/admin/stations/${station.id}/credentials/regenerate`,
          { password },
        ),
      );
    } catch (e) {
      if (e instanceof AdminApiError) {
        setFields(e.fields);
        setError(Object.keys(e.fields).length ? "" : e.message);
      }
    }
  }

  if (creds) {
    const rows: [string, string][] = [
      ["Usuario", creds.username],
      ["Contraseña", creds.password],
      ["Tópico de publicación", creds.topic],
    ];
    return (
      <Modal title={`Nuevas credenciales de ${station.name}`} onClose={onClose}>
        <p
          role="alert"
          className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900"
        >
          Cópielas ahora: <strong>no se volverán a mostrar</strong>. Las anteriores ya no funcionan.
        </p>
        {!creds.broker_synced && (
          <p className="mt-2 text-xs text-slate-500">
            El bróker de este entorno no las tiene instaladas todavía.
          </p>
        )}
        <div className="mt-3 space-y-3">
          {rows.map(([label, value]) => (
            <div key={label}>
              <p className="text-xs font-medium text-slate-500">{label}</p>
              <div className="mt-1 flex gap-2">
                <code className="block flex-1 overflow-x-auto rounded-lg bg-slate-100 px-3 py-2 text-sm">
                  {value}
                </code>
                <Button
                  type="button"
                  variant="ghost"
                  onClick={() => navigator.clipboard?.writeText(value)}
                >
                  Copiar
                </Button>
              </div>
            </div>
          ))}
        </div>
        <div className="mt-5 flex justify-end">
          <Button onClick={onClose}>Listo</Button>
        </div>
      </Modal>
    );
  }

  return (
    <Modal title={`Regenerar credenciales de ${station.name}`} onClose={onClose}>
      <p className="text-sm text-slate-600">
        Las credenciales actuales dejarán de funcionar de inmediato: la estación no podrá publicar
        hasta que se configure con las nuevas.
      </p>
      <div className="mt-4">
        <Field label="Su contraseña actual" error={fields.password}>
          <input
            className={inputClass}
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </Field>
      </div>
      {error && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-5 flex justify-end gap-2">
        <Button variant="ghost" onClick={onClose}>
          Cancelar
        </Button>
        <Button variant="danger" disabled={!password} onClick={confirm}>
          Regenerar
        </Button>
      </div>
    </Modal>
  );
}

function DisableDialog({
  station,
  onClose,
  onDone,
}: {
  station: AdminStation;
  onClose: () => void;
  onDone: () => void;
}) {
  const [hide, setHide] = useState(false);
  const [error, setError] = useState("");
  async function confirm() {
    try {
      await adminSend("POST", `/admin/stations/${station.id}/disable`, { hide });
      onDone();
    } catch (e) {
      setError(e instanceof AdminApiError ? e.message : "No fue posible deshabilitarla");
    }
  }
  return (
    <Modal title={`Deshabilitar ${station.name}`} onClose={onClose}>
      <p className="text-sm text-slate-600">
        La estación dejará de recibir y mostrar lecturas nuevas.
      </p>
      <label className="mt-3 flex items-center gap-2 text-sm">
        <input type="checkbox" checked={hide} onChange={(e) => setHide(e.target.checked)} />
        <EyeOff size={14} /> Ocultarla también del mapa y del listado público
      </label>
      {error && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-5 flex justify-end gap-2">
        <Button variant="ghost" onClick={onClose}>
          Cancelar
        </Button>
        <Button onClick={confirm}>Deshabilitar</Button>
      </div>
    </Modal>
  );
}

function DeleteDialog({
  station,
  onClose,
  onDone,
}: {
  station: AdminStation;
  onClose: () => void;
  onDone: () => void;
}) {
  const [reason, setReason] = useState("");
  const [password, setPassword] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  async function confirm() {
    try {
      await adminSend("POST", `/admin/stations/${station.id}/delete`, { reason, password });
      onDone();
    } catch (e) {
      if (e instanceof AdminApiError) {
        setFields(e.fields);
        setError(Object.keys(e.fields).length ? "" : e.message);
      }
    }
  }
  return (
    <Modal title={`Eliminar ${station.name}`} onClose={onClose}>
      <p className="text-sm text-slate-600">
        La estación desaparecerá de la plataforma. Sus datos se conservan, pero desde aquí no se
        puede deshacer.
      </p>
      <div className="mt-4 space-y-3">
        <Field label="Motivo de la eliminación" error={fields.reason}>
          <textarea
            className={inputClass}
            rows={2}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          />
        </Field>
        <Field label="Su contraseña actual" error={fields.password}>
          <input
            className={inputClass}
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </Field>
      </div>
      {error && (
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-5 flex justify-end gap-2">
        <Button variant="ghost" onClick={onClose}>
          Cancelar
        </Button>
        <Button variant="danger" disabled={!reason.trim() || !password} onClick={confirm}>
          Eliminar
        </Button>
      </div>
    </Modal>
  );
}
