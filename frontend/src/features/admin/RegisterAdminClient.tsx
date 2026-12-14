"use client";

import Link from "next/link";
import { useState } from "react";
import { adminSend, AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { Button, Field, inputClass, PageHeader } from "@/features/admin/ui";

/** Registrar a otro administrador (V-13): solo nombre y correo. No hay registro público. */
export function RegisterAdminClient() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [created, setCreated] = useState<{ email: string; email_sent: boolean }>();
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setFields({});
    setCreated(undefined);
    setBusy(true);
    try {
      setCreated(
        await adminSend<{ email: string; email_sent: boolean }>("POST", "/admin/administrators", {
          name,
          email,
        }),
      );
      setName("");
      setEmail("");
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setError(Object.keys(err.fields).length ? "Revise los campos marcados" : err.message);
      } else setError("No fue posible registrar al administrador");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Registrar administrador" />
      <Card className="max-w-xl">
        <p className="mb-4 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
          La persona recibirá un correo con un enlace para definir su contraseña y activar la
          cuenta. El enlace vale 24 horas; mientras no lo use, la cuenta queda pendiente de
          activación.
        </p>
        {created && (
          <p
            role="status"
            className={
              created.email_sent
                ? "mb-4 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800"
                : "mb-4 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900"
            }
          >
            {created.email_sent
              ? `Cuenta registrada. Enviamos el enlace de activación a ${created.email}.`
              : `La cuenta de ${created.email} quedó registrada, pero el correo no se pudo enviar. Reenvíe el enlace desde Administradores en un minuto.`}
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
          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <div className="flex gap-2">
            <Button type="submit" disabled={busy || !name.trim() || !email}>
              {busy ? "Enviando…" : "Registrar"}
            </Button>
            <Link href="/admin/administrators">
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
