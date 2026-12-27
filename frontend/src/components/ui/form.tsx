"use client";

import { ChevronDown, Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

/** Campo de texto del diseño: 44 px, borde `#75857C`; al enfocar, borde de 2 px verde oscuro. */
export const inputClass =
  "block min-h-11 w-full rounded-xl border border-field bg-surface px-3 py-2 text-base leading-6 text-ink " +
  "placeholder:text-ink-soft/70 focus:border-brand-dark focus:outline-none focus:ring-1 focus:ring-brand-dark " +
  "disabled:border-disabled disabled:bg-disabled disabled:text-disabled-ink";

/** Título de un campo o grupo de campos. */
export function FieldLabel({
  children,
  hint,
  className,
}: {
  children: ReactNode;
  hint?: ReactNode;
  className?: string;
}) {
  return (
    <span className={cn("mb-1.5 block text-base font-bold leading-6 text-ink", className)}>
      {children}
      {hint && <span className="ml-2 text-sm font-normal text-ink-soft">{hint}</span>}
    </span>
  );
}

/** Lista desplegable con etiqueta encima y flecha del diseño. */
export function SelectField({
  label,
  className,
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & { label: string }) {
  return (
    <label className={cn("block", className)}>
      <FieldLabel>{label}</FieldLabel>
      <span className="relative block">
        <select {...props} className={cn(inputClass, "appearance-none pr-10")}>
          {children}
        </select>
        <ChevronDown
          size={20}
          aria-hidden="true"
          className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-ink"
        />
      </span>
    </label>
  );
}

/** Casilla o botón de radio dentro de un recuadro de 44 px; seleccionado se tiñe de verde tenue. */
export function ChoiceChip({
  type,
  children,
  className,
  ...props
}: Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & {
  type: "checkbox" | "radio";
  children: ReactNode;
}) {
  return (
    <label
      className={cn(
        "flex min-h-11 cursor-pointer items-center gap-3 rounded-xl border bg-surface px-3 py-2 text-base leading-6 text-ink",
        "has-[:checked]:border-brand-dark has-[:checked]:bg-tint has-[:focus-visible]:outline has-[:focus-visible]:outline-[3px] has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-brand-dark",
        props.checked ? "border-brand-dark bg-tint" : "border-field",
        className,
      )}
    >
      <input type={type} className="size-5 shrink-0 cursor-pointer accent-brand-dark" {...props} />
      {children}
    </label>
  );
}

/** Campo de contraseña con el ojo del diseño para mostrar u ocultar lo escrito. */
export function PasswordInput({
  className,
  ...props
}: Omit<InputHTMLAttributes<HTMLInputElement>, "type">) {
  const [visible, setVisible] = useState(false);
  return (
    <span className="relative block">
      <input
        {...props}
        type={visible ? "text" : "password"}
        className={cn(inputClass, "pr-12", className)}
      />
      <button
        type="button"
        aria-label={visible ? "Ocultar contraseña" : "Mostrar contraseña"}
        aria-pressed={visible}
        onClick={() => setVisible((value) => !value)}
        className="absolute right-0.5 top-1/2 inline-flex size-10 -translate-y-1/2 items-center justify-center rounded-xl text-ink hover:bg-tint focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark"
      >
        {visible ? <EyeOff size={20} aria-hidden="true" /> : <Eye size={20} aria-hidden="true" />}
      </button>
    </span>
  );
}
