"use client";

import { Check } from "lucide-react";
import { FieldLabel, PasswordInput } from "@/components/ui/form";
import { cn } from "@/lib/utils";

// Política de contraseñas (RN-14). El servidor la vuelve a comprobar: esto solo guía a la persona.
export const REQUIREMENTS: { label: string; test: (p: string) => boolean }[] = [
  { label: "Mínimo 8 caracteres", test: (p) => p.length >= 8 },
  { label: "Una letra mayúscula", test: (p) => /[A-Z]/.test(p) },
  { label: "Una letra minúscula", test: (p) => /[a-z]/.test(p) },
  { label: "Un número", test: (p) => /\d/.test(p) },
  { label: "Un carácter especial", test: (p) => /[^A-Za-z0-9]/.test(p) },
];

export function passwordIsValid(password: string, confirm: string) {
  return REQUIREMENTS.every((r) => r.test(password)) && password === confirm;
}

/** Formulario de contraseña nueva (C-07): contraseña, requisitos que se van cumpliendo y confirmación. */
export function NewPasswordFields({
  password,
  confirm,
  onPassword,
  onConfirm,
  error,
  label = "Contraseña nueva",
}: {
  password: string;
  confirm: string;
  onPassword: (v: string) => void;
  onConfirm: (v: string) => void;
  error?: string;
  label?: string;
}) {
  const mismatch = confirm !== "" && confirm !== password;
  return (
    <div className="space-y-4">
      <label className="block">
        <FieldLabel>{label}</FieldLabel>
        <PasswordInput
          autoComplete="new-password"
          value={password}
          onChange={(e) => onPassword(e.target.value)}
          className={cn(error && "border-2 border-status-crit")}
        />
        {error && (
          <span role="alert" className="mt-1 block text-sm leading-5 text-[#b91c1c]">
            {error}
          </span>
        )}
      </label>
      <ul className="space-y-1.5 text-sm leading-5" aria-label="Requisitos de la contraseña">
        {REQUIREMENTS.map((r) => {
          const ok = r.test(password);
          return (
            <li key={r.label} className="flex items-center gap-2 text-ink">
              <span
                aria-hidden="true"
                className={cn(
                  "grid size-[18px] shrink-0 place-items-center rounded-full",
                  ok ? "bg-status-ok text-white" : "border border-field",
                )}
              >
                {ok && <Check size={12} strokeWidth={3} />}
              </span>
              <span className={cn("flex-1", !ok && "text-ink-soft")}>{r.label}</span>
              {ok && <span className="text-ink-soft">Cumplido</span>}
              {!ok && <span className="sr-only">(pendiente)</span>}
            </li>
          );
        })}
      </ul>
      <label className="block">
        <FieldLabel>Repite la contraseña</FieldLabel>
        <PasswordInput
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => onConfirm(e.target.value)}
          className={cn(mismatch && "border-2 border-status-crit")}
        />
        {mismatch && (
          <span role="alert" className="mt-1 block text-sm leading-5 text-[#b91c1c]">
            Las contraseñas no coinciden.
          </span>
        )}
      </label>
    </div>
  );
}
