"use client";

import Link from "next/link";
import { useState } from "react";
import { adminSend, AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { NewPasswordFields, passwordIsValid } from "@/features/admin/PasswordFields";
import { Button, Field, inputClass, PageHeader } from "@/features/admin/ui";

/** Registrar a otro administrador (V-13). No hay registro público. */
export function RegisterAdminClient() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [created, setCreated] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setFields({});
    try {
      await adminSend("POST", "/admin/administrators", { name, email, password });
      setCreated(email);
      setName("");
      setEmail("");
      setPassword("");
      setConfirm("");
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setError(Object.keys(err.fields).length ? "Revise los campos marcados" : err.message);
      }
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Registrar administrador" />
      <Card className="max-w-xl">
        <p className="mb-4 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
          La cuenta queda activa de inmediato con la contraseña que defina aquí. Entréguesela a la
          persona por un canal seguro; luego puede cambiarla desde su perfil o con “Olvidé mi
          contraseña”.
        </p>
        {created && (
          <p
            role="status"
            className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800"
          >
            Administrador registrado: {created}
          </p>
        )}
        <form onSubmit={submit} className="space-y-4">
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
          <NewPasswordFields
            label="Contraseña"
            password={password}
            confirm={confirm}
            onPassword={setPassword}
            onConfirm={setConfirm}
            error={fields.password}
          />
          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <div className="flex gap-2">
            <Button
              type="submit"
              disabled={!name.trim() || !email || !passwordIsValid(password, confirm)}
            >
              Registrar
            </Button>
            <Link href="/admin/stations">
              <Button type="button" variant="ghost">
                Cancelar
              </Button>
            </Link>
          </div>
        </form>
      </Card>
    </div>
  );
}
