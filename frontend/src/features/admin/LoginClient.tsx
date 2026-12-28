"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AdminApiError } from "@/api/admin";
import { AccessCard, AccessMessage } from "@/components/layout/access-card";
import { FieldLabel, PasswordInput } from "@/components/ui/form";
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
    <AccessCard
      title="Iniciar sesión"
      intro="Acceso solo para administradores. El mapa y los datos se consultan sin cuenta."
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
        <label className="block">
          <FieldLabel>Contraseña</FieldLabel>
          <PasswordInput
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>
        {error && <AccessMessage tone="error">{error}</AccessMessage>}
        <Button type="submit" disabled={busy || !email || !password} className="w-full">
          {busy ? "Ingresando…" : "Iniciar sesión"}
        </Button>
        <p className="text-center">
          <Link
            href="/recover"
            className="inline-flex min-h-11 items-center font-bold text-brand-dark underline"
          >
            ¿Olvidaste tu contraseña?
          </Link>
        </p>
      </form>
    </AccessCard>
  );
}
