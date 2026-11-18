"use client";

import { Check, Circle } from "lucide-react";
import { Field, inputClass } from "@/features/admin/ui";

// Política de contraseñas (RN-14). El servidor la vuelve a comprobar: esto solo guía a la persona.
export const REQUIREMENTS: { label: string; test: (p: string) => boolean }[] = [
  { label: "Al menos 8 caracteres", test: (p) => p.length >= 8 },
  { label: "Una minúscula", test: (p) => /[a-z]/.test(p) },
  { label: "Una mayúscula", test: (p) => /[A-Z]/.test(p) },
  { label: "Un número", test: (p) => /\d/.test(p) },
  { label: "Un carácter especial", test: (p) => /[^A-Za-z0-9]/.test(p) },
];

export function passwordIsValid(password: string, confirm: string) {
  return REQUIREMENTS.every((r) => r.test(password)) && password === confirm;
}

/** Formulario de contraseña nueva (C-07): contraseña, confirmación y requisitos que se van cumpliendo. */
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
  return (
    <div className="space-y-3">
      <Field label={label} error={error}>
        <input
          className={inputClass}
          type="password"
          autoComplete="new-password"
          value={password}
          onChange={(e) => onPassword(e.target.value)}
        />
      </Field>
      <Field
        label="Confirmar contraseña"
        error={confirm && confirm !== password ? "No coincide" : undefined}
      >
        <input
          className={inputClass}
          type="password"
          autoComplete="new-password"
          value={confirm}
          onChange={(e) => onConfirm(e.target.value)}
        />
      </Field>
      <ul className="space-y-1 text-xs" aria-label="Requisitos de la contraseña">
        {REQUIREMENTS.map((r) => {
          const ok = r.test(password);
          return (
            <li
              key={r.label}
              className={
                ok
                  ? "flex items-center gap-2 text-emerald-700"
                  : "flex items-center gap-2 text-slate-400"
              }
            >
              {ok ? <Check size={13} aria-hidden /> : <Circle size={13} aria-hidden />}
              {r.label}
              <span className="sr-only">{ok ? " (cumplido)" : " (pendiente)"}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
