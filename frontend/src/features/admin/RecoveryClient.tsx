"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { adminGet, adminSend, AdminApiError } from "@/api/admin";
import { AccessCard, AccessMessage } from "@/components/layout/access-card";
import { LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass } from "@/features/admin/ui";
import { NewPasswordFields, passwordIsValid } from "@/features/admin/PasswordFields";

/** Paso 1 de la recuperación (V-10): pedir el enlace. La respuesta es la misma exista o no la cuenta. */
export function ForgotPasswordClient() {
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const r = await adminSend<{ message: string }>("POST", "/auth/forgot-password", { email });
      setMessage(r.message);
    } catch (err) {
      setError(err instanceof AdminApiError ? err.message : "No fue posible enviar la solicitud");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AccessCard
      title="Recuperar contraseña"
      intro="Escribe tu correo y te enviaremos un enlace para crear una contraseña nueva."
    >
      <form onSubmit={submit} className="space-y-4">
        <Field label="Correo electrónico">
          <input
            className={inputClass}
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </Field>
        {message && <AccessMessage tone="ok">{message}</AccessMessage>}
        {error && <AccessMessage tone="error">{error}</AccessMessage>}
        <Button type="submit" disabled={busy || !email} className="w-full">
          {message ? "Reenviar enlace" : "Enviar enlace"}
        </Button>
        <p className="text-sm leading-5 text-ink-soft">
          Si pides varios enlaces seguidos, solo el último sirve.
        </p>
        <p className="text-center">
          <Link
            href="/login"
            className="inline-flex min-h-11 items-center font-bold text-brand-dark underline"
          >
            Volver a iniciar sesión
          </Link>
        </p>
      </form>
    </AccessCard>
  );
}

/** Paso 2 (V-10): definir la contraseña nueva con el enlace recibido. */
export function ResetPasswordClient({ token }: { token: string }) {
  const router = useRouter();
  const [checked, setChecked] = useState<boolean>();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!token) return;
    adminGet<{ valid: boolean }>(`/auth/reset-password/check?token=${encodeURIComponent(token)}`)
      .then((r) => setChecked(r.valid))
      .catch(() => setChecked(false));
  }, [token]);

  // Sin token en la dirección el enlace no es válido: no hace falta preguntar al servidor.
  const valid = token ? checked : false;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setFields({});
    try {
      await adminSend("POST", "/auth/reset-password", { token, new_password: password });
      setDone(true);
      setTimeout(() => router.push("/login"), 2500);
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setError(Object.keys(err.fields).length ? "" : err.message);
      }
    }
  }

  if (valid === undefined) return <LoadingState label="Verificando el enlace…" />;

  return (
    <AccessCard
      title="Crea una contraseña nueva"
      intro={done || !valid ? undefined : "Úsala la próxima vez que inicies sesión."}
    >
      {done ? (
        <AccessMessage tone="ok">
          Listo, tu contraseña cambió. Te llevamos al inicio de sesión…
        </AccessMessage>
      ) : !valid ? (
        <div className="space-y-3">
          <AccessMessage tone="error">
            El enlace no es válido: venció, ya se usó o se pidió uno más reciente.
          </AccessMessage>
          <Link
            href="/recover"
            className="inline-flex min-h-11 items-center font-bold text-brand-dark underline"
          >
            Pedir un enlace nuevo
          </Link>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <NewPasswordFields
            password={password}
            confirm={confirm}
            onPassword={setPassword}
            onConfirm={setConfirm}
            error={fields.new_password}
          />
          {error && <AccessMessage tone="error">{error}</AccessMessage>}
          <Button type="submit" disabled={!passwordIsValid(password, confirm)} className="w-full">
            Guardar contraseña
          </Button>
        </form>
      )}
    </AccessCard>
  );
}
