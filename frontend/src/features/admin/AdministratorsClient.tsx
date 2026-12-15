"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Mail, Pencil, Trash2, UserPlus } from "lucide-react";
import { adminGet, adminSend, AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass, Modal, PageHeader } from "@/features/admin/ui";
import { formatDate } from "@/lib/utils";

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

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Administradores">
        <Link href="/admin/administrators/new">
          <Button>
            <UserPlus size={15} className="mr-1 inline" />
            Registrar administrador
          </Button>
        </Link>
      </PageHeader>
      {notice && (
        <p
          role="status"
          className={
            notice.ok
              ? "rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800"
              : "rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900"
          }
        >
          {notice.text}
        </p>
      )}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {admins.map((a) => (
          <Card key={a.id}>
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <h2 className="truncate text-lg font-bold">{a.name}</h2>
                <p className="mt-1 truncate text-sm text-slate-500">{a.email}</p>
              </div>
              {a.is_me && (
                <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-700">
                  Usted
                </span>
              )}
            </div>
            <span
              className={
                a.state === "New"
                  ? "mt-3 inline-block rounded-full bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-800"
                  : "mt-3 inline-block rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600"
              }
            >
              {a.state === "New" ? "Pendiente de activación" : "Activa"}
            </span>
            <p className="mt-3 text-xs text-slate-400">
              Registrado: {formatDate(a.created_at, true)}
            </p>
            <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
              {a.is_me ? (
                <Link href="/admin/profile">
                  <Button variant="ghost">Mi perfil</Button>
                </Link>
              ) : (
                <>
                  {a.state === "New" && (
                    <Button
                      variant="ghost"
                      aria-label={`Reenviar enlace de activación a ${a.name}`}
                      onClick={() => resend(a)}
                    >
                      <Mail size={14} className="mr-1 inline" />
                      Reenviar enlace
                    </Button>
                  )}
                  <Button
                    variant="ghost"
                    aria-label={`Editar ${a.name}`}
                    onClick={() => setDialog({ kind: "edit", admin: a })}
                  >
                    <Pencil size={14} className="mr-1 inline" />
                    Editar
                  </Button>
                  <Button
                    variant="ghost"
                    className="text-red-600"
                    aria-label={`Eliminar ${a.name}`}
                    onClick={() => setDialog({ kind: "delete", admin: a })}
                  >
                    <Trash2 size={14} className="mr-1 inline" />
                    Eliminar
                  </Button>
                </>
              )}
            </div>
          </Card>
        ))}
      </div>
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
        <p className="text-xs text-slate-500">
          {admin.state === "New"
            ? "Si cambia el correo, el enlace anterior deja de servir y se envía uno al correo nuevo."
            : "Si cambia el correo, la sesión abierta de esa persona se cierra y debe ingresar con el correo nuevo."}
        </p>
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
      <p className="text-sm text-slate-600">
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
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-5 flex justify-end gap-2">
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
