"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { adminGet, adminSend, AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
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
    <div className="mx-auto max-w-sm pt-8">
      <Card>
        <h1 className="text-2xl font-bold">Recuperar contraseña</h1>
        <p className="mt-1 text-sm text-slate-500">
          Escriba su correo y le enviaremos un enlace para definir una nueva.
        </p>
        <form onSubmit={submit} className="mt-6 space-y-4">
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
          {message && (
            <p
              role="status"
              className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800"
            >
              {message}
            </p>
          )}
          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <Button type="submit" disabled={busy || !email} className="w-full">
            {message ? "Reenviar enlace" : "Enviar enlace"}
          </Button>
          <p className="text-xs text-slate-400">
            Si pide varios enlaces seguidos, solo el último sirve.
          </p>
        </form>
        <Link href="/login" className="mt-4 block text-sm text-leaf hover:underline">
          Volver al inicio de sesión
        </Link>
      </Card>
    </div>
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
    <div className="mx-auto max-w-sm pt-8">
      <Card>
        <h1 className="text-2xl font-bold">Nueva contraseña</h1>
        {done ? (
          <p
            role="status"
            className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800"
          >
            Listo, su contraseña cambió. Lo llevamos al inicio de sesión…
          </p>
        ) : !valid ? (
          <div className="mt-4 space-y-3">
            <p role="alert" className="text-sm text-red-600">
              El enlace no es válido: venció, ya se usó o se pidió uno más reciente.
            </p>
            <Link href="/recover" className="text-sm text-leaf hover:underline">
              Pedir un enlace nuevo
            </Link>
          </div>
        ) : (
          <form onSubmit={submit} className="mt-4 space-y-4">
            <NewPasswordFields
              password={password}
              confirm={confirm}
              onPassword={setPassword}
              onConfirm={setConfirm}
              error={fields.new_password}
            />
            {error && (
              <p role="alert" className="text-sm text-red-600">
                {error}
              </p>
            )}
            <Button type="submit" disabled={!passwordIsValid(password, confirm)} className="w-full">
              Guardar contraseña
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
}
