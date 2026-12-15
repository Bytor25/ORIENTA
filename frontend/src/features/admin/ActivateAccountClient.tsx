"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { adminGet, adminSend, AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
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
    <div className="mx-auto max-w-sm pt-8">
      <Card>
        <p className="text-xs font-semibold uppercase tracking-widest text-leaf">ORIENTA</p>
        <h1 className="mt-1 text-2xl font-bold">Activar cuenta</h1>
        {done ? (
          <p
            role="status"
            className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-800"
          >
            Cuenta activada exitosamente. Lo llevamos al inicio de sesión…
          </p>
        ) : !account.valid ? (
          <div className="mt-4 space-y-3">
            <p role="alert" className="text-sm text-red-600">
              El enlace de activación no es válido: venció, ya se usó o se envió uno más reciente.
              Pida a un administrador que lo reenvíe.
            </p>
            <Link href="/login" className="text-sm text-leaf hover:underline">
              Ir al inicio de sesión
            </Link>
          </div>
        ) : (
          <form onSubmit={submit} className="mt-4 space-y-4">
            <p className="text-sm text-slate-600">
              Bienvenido(a), <strong>{account.name}</strong>. Defina la contraseña de la cuenta{" "}
              <span className="break-all">{account.email}</span>.
            </p>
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
              Activar cuenta
            </Button>
          </form>
        )}
      </Card>
    </div>
  );
}
