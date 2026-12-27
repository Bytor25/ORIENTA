"use client";

import Link from "next/link";
import { useState } from "react";
import { adminSend, AdminApiError } from "@/api/admin";
import { Info } from "lucide-react";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Button, ErrorText, Field, inputClass, PageHeader } from "@/features/admin/ui";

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
      <PageHeader title="Registrar administrador" />
      <Card className="max-w-xl p-4 md:p-6">
        <p className="mb-4 flex items-start gap-3 rounded-xl bg-cream px-4 py-3 text-base leading-6 text-ink">
          <Info size={22} className="mt-px shrink-0" aria-hidden="true" />
          <span>
            La persona recibirá un correo con un enlace para definir su contraseña y activar la
            cuenta. El enlace vale 24 horas; mientras no lo use, la cuenta queda pendiente de
            activación.
          </span>
        </p>
        {created && (
          <p
            role="status"
            className={
              created.email_sent
                ? "mb-4 rounded-xl bg-tint px-4 py-3 text-base text-ink"
                : "mb-4 rounded-xl bg-cream px-4 py-3 text-base text-ink"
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
          {error && <ErrorText>{error}</ErrorText>}
          <div className="flex flex-wrap gap-3">
            <Button type="submit" disabled={busy || !name.trim() || !email}>
              {busy ? "Enviando…" : "Registrar"}
            </Button>
            <Link href="/admin/administrators" className={buttonStyles("secondary")}>
              Cancelar
            </Link>
          </div>
        </form>
      </Card>
    </div>
  );
}
