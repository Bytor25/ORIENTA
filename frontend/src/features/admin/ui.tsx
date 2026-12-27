"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { CircleAlert, MoreVertical, X, type LucideIcon } from "lucide-react";
import { Button as UiButton, IconButton, type ButtonVariant } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { FieldLabel } from "@/components/ui/form";
import { cn } from "@/lib/utils";

export { inputClass } from "@/components/ui/form";

export function Field({
  label,
  error,
  hint,
  children,
}: {
  label: string;
  error?: string;
  hint?: string;
  children: React.ReactNode;
}) {
  return (
    <label
      className={cn(
        "block",
        error &&
          "[&_input]:border-2 [&_input]:border-status-crit [&_select]:border-2 [&_select]:border-status-crit",
      )}
    >
      <FieldLabel>{label}</FieldLabel>
      {children}
      {hint && !error && <span className="mt-1 block text-sm leading-5 text-ink-soft">{hint}</span>}
      {error && (
        <span
          role="alert"
          className="mt-1 flex items-start gap-1.5 text-sm leading-5 text-[#b91c1c]"
        >
          <CircleAlert size={16} className="mt-0.5 shrink-0" aria-hidden="true" />
          {error}
        </span>
      )}
    </label>
  );
}

export function Button({
  variant = "primary",
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant | "ghost" }) {
  return (
    <UiButton
      {...props}
      variant={variant === "ghost" ? "secondary" : variant}
      className={className}
    />
  );
}

/** Ventana de confirmación o formulario (C-05): nativa, con foco atrapado; Esc o la X la cierran. */
export function Modal({
  title,
  onClose,
  children,
  wide,
}: {
  title: string;
  onClose: () => void;
  children: React.ReactNode;
  wide?: boolean;
}) {
  return (
    <Dialog
      open
      onClose={onClose}
      label={title}
      className={cn(
        "m-0 h-dvh max-h-none w-full max-w-none bg-transparent md:m-auto md:h-auto md:max-h-[90dvh] md:w-[min(560px,calc(100vw-32px))]",
        wide && "md:w-[min(760px,calc(100vw-32px))]",
      )}
    >
      <div className="flex h-dvh flex-col overflow-hidden bg-surface shadow-[0_8px_32px_rgba(2,68,38,0.35)] md:h-auto md:max-h-[90dvh] md:rounded-xl">
        <header className="flex items-start justify-between gap-4 border-b border-line py-4 pl-5 pr-3 md:pl-6">
          <h2 className="pt-2 text-xl font-bold leading-7 text-brand">{title}</h2>
          <IconButton aria-label="Cerrar" onClick={onClose}>
            <X size={24} aria-hidden="true" />
          </IconButton>
        </header>
        <div className="flex-1 overflow-y-auto px-5 py-5 md:px-6">{children}</div>
      </div>
    </Dialog>
  );
}

/** Botones al pie de una ventana: cancelar a la izquierda de la acción principal. */
export function ModalActions({ children }: { children: React.ReactNode }) {
  return <div className="mt-6 flex flex-wrap justify-end gap-3">{children}</div>;
}

/** Aviso de error dentro de una vista o ventana. */
export function ErrorText({ children }: { children: React.ReactNode }) {
  return (
    <p role="alert" className="flex items-start gap-2 text-sm leading-5 text-[#b91c1c]">
      <CircleAlert size={18} className="mt-px shrink-0" aria-hidden="true" />
      {children}
    </p>
  );
}

/** Título de la vista con subrayado amarillo y, a la derecha, sus acciones principales. */
export function PageHeader({
  title,
  children,
}: {
  /** Sin uso: el diseño ya no lleva antetítulo. Se conserva para no tocar a quien lo pasa. */
  eyebrow?: string;
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 className="hidden text-[32px] font-bold leading-10 text-brand md:block">{title}</h1>
        <div className="mt-1 hidden h-1 w-12 bg-accent md:block" aria-hidden="true" />
        <div className="-mx-4 -mt-6 md:hidden sm:-mx-6">
          <h1 className="bg-brand px-4 py-3 text-2xl font-bold leading-[30px] text-white sm:px-6">
            {title}
          </h1>
        </div>
      </div>
      {children && <div className="flex flex-wrap gap-3 max-md:w-full">{children}</div>}
    </header>
  );
}

export type MenuItem = {
  label: string;
  icon?: LucideIcon;
  onSelect?: () => void;
  href?: string;
  danger?: boolean;
};

/** Menú de acciones de una fila (⋮): se abre sobre la tabla sin recortarse y se cierra con Esc o al elegir. */
export function ActionMenu({ label, items }: { label: string; items: MenuItem[] }) {
  const [pos, setPos] = useState<{ top: number; right: number } | null>(null);
  const button = useRef<HTMLButtonElement>(null);
  const menu = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!pos) return;
    const close = () => setPos(null);
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        close();
        button.current?.focus();
      }
    };
    const onDown = (e: MouseEvent) => {
      if (!menu.current?.contains(e.target as Node) && !button.current?.contains(e.target as Node))
        close();
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    window.addEventListener("scroll", close, true);
    window.addEventListener("resize", close);
    menu.current?.querySelector<HTMLElement>("[role=menuitem]")?.focus();
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
      window.removeEventListener("scroll", close, true);
      window.removeEventListener("resize", close);
    };
  }, [pos]);

  const itemClass = (danger?: boolean) =>
    cn(
      "flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-base leading-6 hover:bg-tint focus-visible:bg-tint focus-visible:outline-none",
      danger ? "text-[#b91c1c]" : "text-ink",
    );

  return (
    <>
      <IconButton
        ref={button}
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={pos !== null}
        onClick={() => {
          const rect = button.current!.getBoundingClientRect();
          setPos(pos ? null : { top: rect.bottom + 4, right: window.innerWidth - rect.right });
        }}
      >
        <MoreVertical size={20} aria-hidden="true" />
      </IconButton>
      {pos && (
        <div
          ref={menu}
          role="menu"
          aria-label={label}
          style={{ top: pos.top, right: pos.right }}
          className="fixed z-40 w-64 rounded-xl border border-line bg-surface p-2 shadow-[0_8px_24px_rgba(0,0,0,0.18)]"
        >
          {items.map((item, index) => {
            const Icon = item.icon;
            const content = (
              <>
                {Icon && <Icon size={20} aria-hidden="true" className="shrink-0" />}
                {item.label}
              </>
            );
            const separated = item.danger && index > 0;
            return (
              <div key={item.label} className={cn(separated && "mt-1 border-t border-line pt-1")}>
                {item.href ? (
                  <Link
                    role="menuitem"
                    href={item.href}
                    onClick={() => setPos(null)}
                    className={itemClass(item.danger)}
                  >
                    {content}
                  </Link>
                ) : (
                  <button
                    role="menuitem"
                    type="button"
                    className={itemClass(item.danger)}
                    onClick={() => {
                      setPos(null);
                      item.onSelect?.();
                    }}
                  >
                    {content}
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </>
  );
}

/** Clases de las tablas del diseño: encabezado tenue y filas separadas por una línea. */
export const tableClass = "w-full text-left text-base leading-6 text-ink";
export const thClass = "border-b border-line bg-canvas px-3 py-2.5 font-bold";
export const tdClass = "border-b border-line px-3 py-3 align-middle";
