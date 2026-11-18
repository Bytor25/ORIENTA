"use client";

import { useState } from "react";
import { adminSend, AdminApiError, type Admin } from "@/api/admin";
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

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="MI CUENTA" title="Perfil" />
      <Card className="max-w-xl space-y-4">
        <dl className="space-y-3 text-sm">
          <div>
            <dt className="text-xs font-medium text-slate-500">Nombre</dt>
            {editing ? (
              <dd className="mt-1">
                <input
                  className={inputClass}
                  aria-label="Nombre"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
                {error && (
                  <p role="alert" className="mt-1 text-xs text-red-600">
                    {error}
                  </p>
                )}
              </dd>
            ) : (
              <dd className="mt-1 text-base font-semibold">{admin.name}</dd>
            )}
          </div>
          <div>
            <dt className="text-xs font-medium text-slate-500">Correo (no se puede cambiar)</dt>
            <dd className="mt-1">{admin.email}</dd>
          </div>
          <div>
            <dt className="text-xs font-medium text-slate-500">Rol</dt>
            <dd className="mt-1">Administrador</dd>
          </div>
        </dl>
        {saved && !editing && (
          <p role="status" className="text-sm text-emerald-700">
            {saved}
          </p>
        )}
        <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-4">
          {editing ? (
            <>
              <Button onClick={save}>Guardar</Button>
              <Button
                variant="ghost"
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
              variant="ghost"
              onClick={() => {
                setEditing(true);
                setSaved("");
              }}
            >
              Editar perfil
            </Button>
          )}
          <Button variant="ghost" onClick={() => setDialog("password")}>
            Cambiar contraseña
          </Button>
          <Link href="/admin/administrators/new">
            <Button variant="ghost">Registrar administrador</Button>
          </Link>
          <Button variant="ghost" className="text-red-600" onClick={() => setDialog("delete")}>
            Eliminar cuenta
          </Button>
        </div>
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
        <p role="status" className="text-sm text-emerald-700">
          Contraseña cambiada. Por seguridad debe iniciar sesión de nuevo…
        </p>
      ) : (
        <>
          <div className="max-h-[65vh] space-y-3 overflow-y-auto pr-1">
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
            <Link href="/recover" className="block text-xs text-leaf hover:underline">
              Olvidé mi contraseña
            </Link>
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
        className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800"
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
        <p role="alert" className="mt-3 text-sm text-red-600">
          {error}
        </p>
      )}
      <div className="mt-5 flex justify-end gap-2">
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
