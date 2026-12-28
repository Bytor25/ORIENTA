"use client";

import { useState } from "react";
import { adminSend, AdminApiError, type Admin } from "@/api/admin";
import { CircleCheck, KeyRound, Pencil, Plus, Trash2 } from "lucide-react";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/features/admin/AuthProvider";
import { NewPasswordFields, passwordIsValid } from "@/features/admin/PasswordFields";
import { Button, Field, inputClass, Modal, PageHeader } from "@/features/admin/ui";
import Link from "next/link";

type Dialog = "password" | "delete" | null;

/** Perfil (V-11, V-12), cambio de contraseña (V-21) y eliminación de la cuenta (V-19). */
export function ProfileClient() {
  const { admin, setAdmin } = useAuth();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(admin?.name ?? "");
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const [dialog, setDialog] = useState<Dialog>(null);

  if (!admin) return null;

  async function save() {
    setError("");
    try {
      const updated = await adminSend<Admin>("PATCH", "/admin/profile", { name });
      setAdmin(updated);
      setEditing(false);
      setSaved("Nombre actualizado");
    } catch (e) {
      setError(
        e instanceof AdminApiError
          ? (Object.values(e.fields)[0] ?? e.message)
          : "No fue posible guardar",
      );
    }
  }

  const row = "grid gap-1 border-b border-line py-3 md:grid-cols-[216px_1fr] md:gap-4";
  return (
    <div className="space-y-6">
      <PageHeader title="Mi perfil" />
      <Card className="p-4 md:p-6">
        <h2 className="text-xl font-bold leading-7 text-ink">Datos de la cuenta</h2>
        <dl className="mt-3 text-base leading-6">
          <div className={row}>
            <dt className="text-ink-soft">Nombre</dt>
            {editing ? (
              <dd>
                <input
                  className={inputClass}
                  aria-label="Nombre"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
                {error && (
                  <p role="alert" className="mt-1 text-sm text-[#b91c1c]">
                    {error}
                  </p>
                )}
              </dd>
            ) : (
              <dd className="font-bold text-ink">{admin.name}</dd>
            )}
          </div>
          <div className={row}>
            <dt className="text-ink-soft">Correo electrónico</dt>
            <dd>
              <span className="font-bold text-ink">{admin.email}</span>
              <span className="block text-sm leading-5 text-ink-soft">No se puede cambiar.</span>
            </dd>
          </div>
          <div className={row}>
            <dt className="text-ink-soft">Rol</dt>
            <dd className="font-bold text-ink">Administrador</dd>
          </div>
        </dl>
        {saved && !editing && (
          <p role="status" className="mt-3 flex items-center gap-2 text-base text-ink">
            <CircleCheck size={20} aria-hidden="true" />
            {saved}
          </p>
        )}
        <div className="mt-4 flex flex-wrap gap-3">
          {editing ? (
            <>
              <Button onClick={save}>Guardar</Button>
              <Button
                variant="secondary"
                onClick={() => {
                  setEditing(false);
                  setName(admin.name);
                  setError("");
                }}
              >
                Cancelar
              </Button>
            </>
          ) : (
            <Button
              onClick={() => {
                setEditing(true);
                setSaved("");
              }}
            >
              <Pencil size={20} aria-hidden="true" />
              Editar perfil
            </Button>
          )}
          <Button variant="secondary" onClick={() => setDialog("password")}>
            <KeyRound size={20} aria-hidden="true" />
            Cambiar contraseña
          </Button>
          <Link href="/admin/administrators/new" className={buttonStyles("secondary")}>
            <Plus size={20} aria-hidden="true" />
            Registrar administrador
          </Link>
        </div>
      </Card>
      <Card className="flex flex-wrap items-center justify-between gap-4 p-4 md:p-6">
        <div>
          <h2 className="text-xl font-bold leading-7 text-ink">Eliminar cuenta</h2>
          <p className="text-base leading-6 text-ink-soft">
            Perderás el acceso de administrador a la plataforma.
          </p>
        </div>
        <Button variant="dangerOutline" onClick={() => setDialog("delete")}>
          <Trash2 size={20} aria-hidden="true" />
          Eliminar cuenta
        </Button>
      </Card>
      {dialog === "password" && <ChangePasswordDialog onClose={() => setDialog(null)} />}
      {dialog === "delete" && <DeleteAccountDialog onClose={() => setDialog(null)} />}
    </div>
  );
}

function ChangePasswordDialog({ onClose }: { onClose: () => void }) {
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  async function save() {
    setError("");
    setFields({});
    try {
      await adminSend("POST", "/auth/change-password", {
        current_password: current,
        new_password: password,
      });
      setDone(true);
      // El servidor cierra todas las sesiones al cambiar la contraseña, también esta.
      setTimeout(() => window.location.assign("/login"), 2500);
    } catch (e) {
      if (e instanceof AdminApiError) {
        setFields(e.fields);
        setError(Object.keys(e.fields).length ? "" : e.message);
      }
    }
  }

  return (
    <Modal title="Cambiar contraseña" onClose={onClose}>
      {done ? (
        <p role="status" className="text-sm text-ink">
          Contraseña cambiada. Por seguridad debe iniciar sesión de nuevo…
        </p>
      ) : (
        <>
          <div className="space-y-4">
            <Field label="Contraseña actual" error={fields.current_password}>
              <input
                className={inputClass}
                type="password"
                autoComplete="current-password"
                value={current}
                onChange={(e) => setCurrent(e.target.value)}
              />
            </Field>
            <NewPasswordFields
              password={password}
              confirm={confirm}
              onPassword={setPassword}
              onConfirm={setConfirm}
              error={fields.new_password}
            />
            <Link
              href="/recover"
              className="inline-flex min-h-11 items-center text-base text-brand-dark underline"
            >
              Olvidé mi contraseña
            </Link>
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
            <Button disabled={!current || !passwordIsValid(password, confirm)} onClick={save}>
              Guardar
            </Button>
          </div>
        </>
      )}
    </Modal>
  );
}

function DeleteAccountDialog({ onClose }: { onClose: () => void }) {
  const [password, setPassword] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");

  async function confirm() {
    setError("");
    setFields({});
    try {
      await adminSend("POST", "/admin/profile/delete", { password });
      window.location.assign("/"); // recarga completa: la cuenta ya no existe y la cookie se borró
    } catch (e) {
      if (e instanceof AdminApiError) {
        setFields(e.fields);
        setError(Object.keys(e.fields).length ? "" : e.message);
      }
    }
  }

  return (
    <Modal title="Eliminar mi cuenta" onClose={onClose}>
      <p
        role="alert"
        className="rounded-xl border border-status-crit bg-surface px-3 py-2 text-sm text-[#b91c1c]"
      >
        Esta acción es <strong>irreversible</strong>. Su nombre, correo y contraseña se borran; las
        acciones que hizo quedarán como “Usuario no disponible”. No se puede reactivar la cuenta.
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
          Eliminar mi cuenta
        </Button>
      </div>
    </Modal>
  );
}
