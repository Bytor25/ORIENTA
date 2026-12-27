"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { adminGet, adminSend, AdminApiError } from "@/api/admin";
import { AccessCard, AccessMessage } from "@/components/layout/access-card";
import { LoadingState } from "@/components/ui/states";
import { Button } from "@/features/admin/ui";
import { NewPasswordFields, passwordIsValid } from "@/features/admin/PasswordFields";

interface Check {
  valid: boolean;
  name: string | null;
  email: string | null;
}

const INVALID: Check = { valid: false, name: null, email: null };

/** Activación de cuenta (V-36): el administrador nuevo define su contraseña con el enlace del correo. */
export function ActivateAccountClient({ token }: { token: string }) {
  const router = useRouter();
  const [checked, setChecked] = useState<Check>();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!token) return;
    adminGet<Check>(`/auth/activation/check?token=${encodeURIComponent(token)}`)
      .then(setChecked)
      .catch(() => setChecked(INVALID));
  }, [token]);

  // Sin token en la dirección el enlace no es válido: no hace falta preguntar al servidor.
  const account = token ? checked : INVALID;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setFields({});
    try {
      await adminSend("POST", "/auth/activation", { token, new_password: password });
      setDone(true);
      setTimeout(() => router.push("/login"), 2500);
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setError(Object.keys(err.fields).length ? "" : err.message);
      } else setError("No fue posible activar la cuenta");
    }
  }

  if (!account) return <LoadingState label="Verificando el enlace…" />;

  return (
    <AccessCard
      title="Activa tu cuenta"
      intro={
        done || !account.valid
          ? undefined
          : "Crea tu contraseña para empezar a administrar ORIENTA."
      }
    >
      {done ? (
        <AccessMessage tone="ok">
          Cuenta activada exitosamente. Te llevamos al inicio de sesión…
        </AccessMessage>
      ) : !account.valid ? (
        <div className="space-y-3">
          <AccessMessage tone="error">
            El enlace de activación no es válido: venció, ya se usó o se envió uno más reciente.
            Pide a un administrador que lo reenvíe.
          </AccessMessage>
          <Link
            href="/login"
            className="inline-flex min-h-11 items-center font-bold text-brand-dark underline"
          >
            Ir al inicio de sesión
          </Link>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-4">
          <div>
            <p className="text-base font-bold leading-6 text-ink">Correo electrónico</p>
            <p className="break-all text-sm leading-5 text-ink">{account.email}</p>
            {account.name && <p className="text-sm leading-5 text-ink-soft">{account.name}</p>}
          </div>
          <NewPasswordFields
            password={password}
            confirm={confirm}
            onPassword={setPassword}
            onConfirm={setConfirm}
            error={fields.new_password}
          />
          {error && <AccessMessage tone="error">{error}</AccessMessage>}
          <Button type="submit" disabled={!passwordIsValid(password, confirm)} className="w-full">
            Activar cuenta
          </Button>
        </form>
      )}
    </AccessCard>
  );
}
