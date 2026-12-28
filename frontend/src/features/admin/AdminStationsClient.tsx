"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  Check,
  Cpu,
  Eye,
  EyeOff,
  KeyRound,
  Minus,
  Pause,
  Pencil,
  Plus,
  Power,
  Search,
  Trash2,
  TriangleAlert,
  X,
  type LucideIcon,
} from "lucide-react";
import {
  adminGet,
  adminSend,
  AdminApiError,
  type AdminStation,
  type Credentials,
} from "@/api/admin";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { FieldLabel } from "@/components/ui/form";
import { StatusPill, type StatusTone } from "@/components/ui/status-pill";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import {
  ActionMenu,
  Button,
  ErrorText,
  Field,
  inputClass,
  Modal,
  PageHeader,
  tableClass,
  tdClass,
  thClass,
  type MenuItem,
} from "@/features/admin/ui";
import { formatDateTime } from "@/lib/utils";

type Dialog =
  | { kind: "disable"; station: AdminStation }
  | { kind: "delete"; station: AdminStation }
  | { kind: "credentials"; station: AdminStation };

const stateStyle: Record<string, { tone: StatusTone; icon: LucideIcon; label: string }> = {
  NoData: { tone: "nodata", icon: Minus, label: "Sin datos" },
  Active: { tone: "ok", icon: Check, label: "Activa" },
  Warning: { tone: "warn", icon: TriangleAlert, label: "Advertencia" },
  Error: { tone: "crit", icon: X, label: "Con error" },
  Inactive: { tone: "inactive", icon: Pause, label: "Deshabilitada" },
  Hidden: { tone: "hidden", icon: EyeOff, label: "Oculta" },
};

export function AdminStationsClient() {
  const [stations, setStations] = useState<AdminStation[]>();
  const [error, setError] = useState("");
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [notice, setNotice] = useState("");
  const [search, setSearch] = useState("");

  const load = useCallback(() => {
    adminGet<AdminStation[]>("/admin/stations")
      .then(setStations)
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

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

  const term = search.trim().toLowerCase();
  const shown = term
    ? stations.filter((s) =>
        [s.name, s.code, s.address ?? ""].some((text) => text.toLowerCase().includes(term)),
      )
    : stations;

  const menuFor = (s: AdminStation): MenuItem[] => [
    { label: "Editar estación", icon: Pencil, href: `/admin/stations/${s.id}` },
    { label: "Sensores de la estación", icon: Cpu, href: `/admin/stations/${s.id}#sensores` },
    ...(s.action_label
      ? [
          {
            label: s.action_label === "Mostrar" ? "Mostrar" : s.action_label,
            icon: s.action_label === "Mostrar" ? Eye : Power,
            onSelect: () => act(s),
          },
        ]
      : []),
    {
      label: "Regenerar credenciales",
      icon: KeyRound,
      onSelect: () => setDialog({ kind: "credentials", station: s }),
    },
    {
      label: "Eliminar estación",
      icon: Trash2,
      danger: true,
      onSelect: () => setDialog({ kind: "delete", station: s }),
    },
  ];

  const stateOf = (s: AdminStation) => stateStyle[s.state] ?? stateStyle.NoData;
  const stationLink = (s: AdminStation) => (
    <Link
      href={`/stations/${encodeURIComponent(s.code)}`}
      className="font-bold text-brand-dark underline"
    >
      {s.name}
    </Link>
  );

  return (
    <div className="space-y-6">
      <PageHeader title="Administrar estaciones">
        <Link href="/admin/stations/deleted" className={buttonStyles("secondary")}>
          Estaciones eliminadas
        </Link>
        <Link href="/admin/stations/new" className={buttonStyles("primary")}>
          <Plus size={20} aria-hidden="true" />
          Crear estación
        </Link>
      </PageHeader>

      {notice && <ErrorText>{notice}</ErrorText>}

      {stations.length === 0 ? (
        <EmptyState
          title="Aún no hay estaciones registradas"
          message="Crea la primera estación para empezar."
        />
      ) : (
        <Card className="p-4 md:p-6">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <label className="block w-full md:w-[360px]">
              <FieldLabel>Buscar estación</FieldLabel>
              <span className="relative block">
                <Search
                  size={20}
                  aria-hidden="true"
                  className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-soft"
                />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Nombre, ID o dirección"
                  className={`${inputClass} pl-10`}
                />
              </span>
            </label>
            <p className="text-sm leading-5 text-ink-soft">
              {shown.length} {shown.length === 1 ? "estación" : "estaciones"}
            </p>
          </div>

          {shown.length === 0 ? (
            <p className="mt-5 text-base text-ink-soft">No hay estaciones para esta búsqueda.</p>
          ) : (
            <>
              <table className={`${tableClass} mt-5 max-md:hidden`}>
                <thead>
                  <tr>
                    {["Estación", "Estado", "Dirección", "Sensores", "Último dato"].map((h) => (
                      <th key={h} scope="col" className={thClass}>
                        {h}
                      </th>
                    ))}
                    <th scope="col" className={`${thClass} text-right`}>
                      Acciones
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {shown.map((s) => {
                    const st = stateOf(s);
                    return (
                      <tr key={s.id}>
                        <td className={tdClass}>
                          {stationLink(s)}
                          <span className="block text-sm leading-5 text-ink-soft">ID {s.code}</span>
                        </td>
                        <td className={tdClass}>
                          <StatusPill tone={st.tone} icon={st.icon} label={st.label} />
                        </td>
                        <td className={tdClass}>{s.address ?? "Sin dirección registrada"}</td>
                        <td className={tdClass}>{sensorCount(s)}</td>
                        <td className={tdClass}>{formatDateTime(s.last_message_at)}</td>
                        <td className={`${tdClass} text-right`}>
                          <ActionMenu label={`Acciones de ${s.name}`} items={menuFor(s)} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>

              <ul className="mt-4 divide-y divide-line border-t border-line md:hidden">
                {shown.map((s) => {
                  const st = stateOf(s);
                  return (
                    <li key={s.id} className="flex items-start justify-between gap-2 py-3">
                      <div className="min-w-0 space-y-1">
                        <p className="text-lg leading-6">{stationLink(s)}</p>
                        <p className="text-sm leading-5 text-ink-soft">ID {s.code}</p>
                        <StatusPill tone={st.tone} icon={st.icon} label={st.label} />
                        <p className="text-sm leading-5 text-ink-soft">
                          {s.address ?? "Sin dirección registrada"}
                        </p>
                        <p className="text-sm leading-5 text-ink-soft">
                          {sensorCount(s)} · {formatDateTime(s.last_message_at)}
                        </p>
                      </div>
                      <ActionMenu label={`Acciones de ${s.name}`} items={menuFor(s)} />
                    </li>
                  );
                })}
              </ul>
            </>
          )}
        </Card>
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

const sensorCount = (s: AdminStation) =>
  `${s.sensors.length} ${s.sensors.length === 1 ? "sensor" : "sensores"}`;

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
          className="rounded-xl border border-cream bg-cream px-3 py-2 text-sm text-ink"
        >
          Cópielas ahora: <strong>no se volverán a mostrar</strong>. Las anteriores ya no funcionan.
        </p>
        {!creds.broker_synced && (
          <p className="mt-2 text-xs text-ink-soft">
            El bróker de este entorno no las tiene instaladas todavía.
          </p>
        )}
        <div className="mt-3 space-y-3">
          {rows.map(([label, value]) => (
            <div key={label}>
              <p className="text-xs font-medium text-ink-soft">{label}</p>
              <div className="mt-1 flex gap-2">
                <code className="block flex-1 overflow-x-auto rounded-xl bg-canvas px-3 py-2 text-sm">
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
      <p className="text-sm text-ink-soft">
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
        <p role="alert" className="mt-3 text-sm text-[#b91c1c]">
          {error}
        </p>
      )}
      <div className="mt-6 flex flex-wrap justify-end gap-3">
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
      <p className="text-sm text-ink-soft">
        La estación dejará de recibir y mostrar lecturas nuevas.
      </p>
      <label className="mt-3 flex items-center gap-2 text-sm">
        <input type="checkbox" checked={hide} onChange={(e) => setHide(e.target.checked)} />
        <EyeOff size={14} /> Ocultarla también del mapa y del listado público
      </label>
      {error && (
        <p role="alert" className="mt-3 text-sm text-[#b91c1c]">
          {error}
        </p>
      )}
      <div className="mt-6 flex flex-wrap justify-end gap-3">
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
      <p className="text-sm text-ink-soft">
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
        <p role="alert" className="mt-3 text-sm text-[#b91c1c]">
          {error}
        </p>
      )}
      <div className="mt-6 flex flex-wrap justify-end gap-3">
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
