"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Check, CircleCheck, Info, Mail, Pencil, Plus, Trash2 } from "lucide-react";
import { adminGet, adminSend, AdminApiError } from "@/api/admin";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { StatusPill } from "@/components/ui/status-pill";
import { ErrorState, LoadingState } from "@/components/ui/states";
import {
  Button,
  Field,
  inputClass,
  Modal,
  PageHeader,
  tableClass,
  tdClass,
  thClass,
} from "@/features/admin/ui";
import { formatDateTime } from "@/lib/utils";

interface AdminItem {
  id: string;
  name: string;
  email: string;
  state: string;
  created_at: string | null;
  is_me: boolean;
}

type Dialog = { kind: "edit"; admin: AdminItem } | { kind: "delete"; admin: AdminItem };

/** Administradores (V-33), con edición (V-34) y eliminación (V-35) de las demás cuentas. */
export function AdministratorsClient() {
  const [admins, setAdmins] = useState<AdminItem[]>();
  const [error, setError] = useState("");
  const [dialog, setDialog] = useState<Dialog | null>(null);
  const [notice, setNotice] = useState<{ ok: boolean; text: string }>();

  const load = useCallback(() => {
    adminGet<AdminItem[]>("/admin/administrators")
      .then(setAdmins)
      .catch((e: Error) => setError(e.message));
  }, []);
  useEffect(load, [load]);

  async function resend(admin: AdminItem) {
    setNotice(undefined);
    try {
      const r = await adminSend<{ email_sent: boolean }>(
        "POST",
        `/admin/administrators/${admin.id}/resend-activation`,
      );
      setNotice(
        r.email_sent
          ? { ok: true, text: `Enlace de activación reenviado a ${admin.email}.` }
          : { ok: false, text: "No se pudo enviar el correo. Revise la configuración del correo." },
      );
    } catch (e) {
      setNotice({
        ok: false,
        text: e instanceof AdminApiError ? e.message : "No fue posible reenviar el enlace",
      });
    }
  }

  if (error) return <ErrorState message={error} />;
  if (!admins) return <LoadingState />;

  const actions = (a: AdminItem) =>
    a.is_me ? (
      <Link href="/admin/profile" className={buttonStyles("secondary")}>
        Mi perfil
      </Link>
    ) : (
      <>
        {a.state === "New" && (
          <Button
            variant="secondary"
            aria-label={`Reenviar enlace de activación a ${a.name}`}
            onClick={() => resend(a)}
          >
            <Mail size={20} aria-hidden="true" />
            Reenviar enlace
          </Button>
        )}
        <Button
          variant="secondary"
          aria-label={`Editar ${a.name}`}
          onClick={() => setDialog({ kind: "edit", admin: a })}
        >
          <Pencil size={20} aria-hidden="true" />
          Editar
        </Button>
        <Button
          variant="dangerOutline"
          aria-label={`Eliminar ${a.name}`}
          onClick={() => setDialog({ kind: "delete", admin: a })}
        >
          <Trash2 size={20} aria-hidden="true" />
          Eliminar
        </Button>
      </>
    );
  const status = (a: AdminItem) =>
    a.state === "New" ? (
      <StatusPill tone="pending" icon={Mail} label="Pendiente de activación" />
    ) : (
      <StatusPill tone="ok" icon={Check} label="Activa" />
    );
  const you = (a: AdminItem) =>
    a.is_me && (
      <span className="ml-2 rounded-xl bg-tint px-2 py-0.5 text-xs font-bold leading-4 text-brand-dark">
        Tú
      </span>
    );

  return (
    <div className="space-y-6">
      <PageHeader title="Administradores">
        <Link href="/admin/administrators/new" className={buttonStyles("primary")}>
          <Plus size={20} aria-hidden="true" />
          Registrar administrador
        </Link>
      </PageHeader>
      {notice &&
        (notice.ok ? (
          <p
            role="status"
            className="flex items-start gap-3 rounded-xl bg-tint px-4 py-3 text-base text-ink"
          >
            <CircleCheck size={22} className="mt-px shrink-0" aria-hidden="true" />
            {notice.text}
          </p>
        ) : (
          <p
            role="status"
            className="flex items-start gap-3 rounded-xl bg-cream px-4 py-3 text-base text-ink"
          >
            <Info size={22} className="mt-px shrink-0" aria-hidden="true" />
            {notice.text}
          </p>
        ))}
      <Card className="p-4 md:p-6">
        <p className="text-right text-sm leading-5 text-ink-soft">
          {admins.length} {admins.length === 1 ? "administrador" : "administradores"}
        </p>
        <table className={`${tableClass} mt-3 max-md:hidden`}>
          <thead>
            <tr>
              {["Nombre", "Correo electrónico", "Estado de la cuenta", "Registro", "Acciones"].map(
                (h) => (
                  <th key={h} scope="col" className={thClass}>
                    {h}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {admins.map((a) => (
              <tr key={a.id}>
                <td className={`${tdClass} font-bold`}>
                  {a.name}
                  {you(a)}
                </td>
                <td className={`${tdClass} break-all`}>{a.email}</td>
                <td className={tdClass}>{status(a)}</td>
                <td className={tdClass}>{formatDateTime(a.created_at)}</td>
                <td className={tdClass}>
                  <div className="flex flex-wrap gap-2">{actions(a)}</div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <ul className="mt-3 divide-y divide-line border-t border-line md:hidden">
          {admins.map((a) => (
            <li key={a.id} className="space-y-2 py-4">
              <p className="text-lg font-bold leading-6 text-ink">
                {a.name}
                {you(a)}
              </p>
              <p className="break-all text-base text-ink">{a.email}</p>
              {status(a)}
              <p className="text-sm text-ink-soft">Registro: {formatDateTime(a.created_at)}</p>
              <div className="flex flex-wrap gap-2 pt-1">{actions(a)}</div>
            </li>
          ))}
        </ul>
      </Card>
      {dialog?.kind === "edit" && (
        <EditDialog
          admin={dialog.admin}
          onClose={() => setDialog(null)}
          onDone={(emailSent) => {
            setDialog(null);
            if (emailSent !== null) {
              setNotice(
                emailSent
                  ? { ok: true, text: "Enviamos un enlace de activación al correo nuevo." }
                  : {
                      ok: false,
                      text: "El correo cambió, pero no se pudo enviar el enlace nuevo.",
                    },
              );
            }
            load();
          }}
        />
      )}
      {dialog?.kind === "delete" && (
        <DeleteDialog
          admin={dialog.admin}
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

function useFormErrors() {
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const fail = (e: unknown) => {
    if (e instanceof AdminApiError) {
      setFields(e.fields);
      setError(Object.keys(e.fields).length ? "" : e.message);
    } else setError("No fue posible completar la acción");
  };
  const reset = () => {
    setFields({});
    setError("");
  };
  return { fields, error, fail, reset };
}

function EditDialog({
  admin,
  onClose,
  onDone,
}: {
  admin: AdminItem;
  onClose: () => void;
  onDone: (emailSent: boolean | null) => void;
}) {
  const [name, setName] = useState(admin.name);
  const [email, setEmail] = useState(admin.email);
  const { fields, error, fail, reset } = useFormErrors();

  async function save() {
    reset();
    try {
      const r = await adminSend<{ email_sent: boolean | null }>(
        "PATCH",
        `/admin/administrators/${admin.id}`,
        { name, email },
      );
      onDone(r.email_sent);
    } catch (e) {
      fail(e);
    }
  }

  return (
    <Modal title={`Editar a ${admin.name}`} onClose={onClose}>
      <div className="space-y-3">
        <Field label="Nombre" error={fields.name}>
          <input className={inputClass} value={name} onChange={(e) => setName(e.target.value)} />
        </Field>
        <Field label="Correo electrónico" error={fields.email}>
          <input
            className={inputClass}
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </Field>
        <p className="text-sm text-ink-soft">
          {admin.state === "New"
            ? "Si cambia el correo, el enlace anterior deja de servir y se envía uno al correo nuevo."
            : "Si cambia el correo, la sesión abierta de esa persona se cierra y debe ingresar con el correo nuevo."}
        </p>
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
        <Button disabled={!name.trim() || !email.trim()} onClick={save}>
          Guardar
        </Button>
      </div>
    </Modal>
  );
}

function DeleteDialog({
  admin,
  onClose,
  onDone,
}: {
  admin: AdminItem;
  onClose: () => void;
  onDone: () => void;
}) {
  const [password, setPassword] = useState("");
  const { fields, error, fail, reset } = useFormErrors();

  async function confirm() {
    reset();
    try {
      await adminSend("POST", `/admin/administrators/${admin.id}/delete`, { password });
      onDone();
    } catch (e) {
      fail(e);
    }
  }

  return (
    <Modal title={`Eliminar a ${admin.name}`} onClose={onClose}>
      <p className="text-sm text-ink-soft">
        La cuenta de {admin.email} se elimina y no se puede reactivar: se cierra su sesión y sus
        datos personales se reemplazan. Esta acción es irreversible.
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
          Eliminar
        </Button>
      </div>
    </Modal>
  );
}
