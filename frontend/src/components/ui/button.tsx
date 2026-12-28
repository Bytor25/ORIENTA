import type { ButtonHTMLAttributes, ComponentProps } from "react";
import { cn } from "@/lib/utils";

export type ButtonVariant = "primary" | "secondary" | "text" | "danger" | "dangerOutline";

const base =
  "inline-flex min-h-11 items-center justify-center gap-2 rounded-xl border px-[18px] py-2.5 text-base font-bold leading-6 transition-colors " +
  "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark " +
  "disabled:cursor-not-allowed disabled:border-disabled disabled:bg-disabled disabled:text-disabled-ink disabled:no-underline";

const variants: Record<ButtonVariant, string> = {
  primary: "border-brand-dark bg-brand-dark text-white hover:bg-brand-pressed",
  secondary: "border-brand-dark bg-surface text-brand-dark hover:bg-tint",
  text: "border-transparent bg-transparent text-brand-dark underline hover:bg-tint",
  danger: "border-status-crit bg-status-crit text-white hover:bg-red-700",
  dangerOutline: "border-status-crit bg-surface text-[#b91c1c] hover:bg-red-50",
};

/** Clases de un botón del diseño; sirven también para dar aspecto de botón a un enlace. */
export function buttonStyles(variant: ButtonVariant = "primary", className?: string) {
  return cn(base, variants[variant], className);
}

export function Button({
  variant = "primary",
  className,
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  return <button type={type} className={buttonStyles(variant, className)} {...props} />;
}

/** Botón de solo ícono de 44 px (cerrar, mostrar contraseña…). Siempre lleva `aria-label`. */
export function IconButton({
  className,
  type = "button",
  ...props
}: ComponentProps<"button"> & { "aria-label": string }) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex size-11 shrink-0 items-center justify-center rounded-xl text-ink transition-colors hover:bg-tint",
        "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark",
        className,
      )}
      {...props}
    />
  );
}
