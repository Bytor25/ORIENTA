"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AdminApiError } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/features/admin/AuthProvider";
import { Button, Field, inputClass } from "@/features/admin/ui";

export function LoginClient() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await login(email, password);
      router.push("/admin/stations");
    } catch (err) {
      // El servidor responde igual ante cualquier fallo: no revela si el correo existe.
      setError(err instanceof AdminApiError ? err.message : "No fue posible iniciar sesión");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-sm pt-8">
      <Card>
        <h1 className="text-2xl font-bold">Iniciar sesión</h1>
        <p className="mt-1 text-sm text-slate-500">Solo para administradores de la plataforma.</p>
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
          <Field label="Contraseña">
            <input
              className={inputClass}
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </Field>
          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <Button type="submit" disabled={busy || !email || !password} className="w-full">
            {busy ? "Ingresando…" : "Ingresar"}
          </Button>
        </form>
        <div className="mt-4 flex flex-col gap-1 text-sm">
          <Link href="/recover" className="text-leaf hover:underline">
            ¿Olvidó su contraseña?
          </Link>
          <Link href="/" className="text-slate-500 hover:underline">
            Volver al mapa
          </Link>
        </div>
      </Card>
    </div>
  );
}
