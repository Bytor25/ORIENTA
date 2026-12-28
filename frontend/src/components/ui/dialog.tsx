"use client";

import { useEffect, useRef } from "react";
import { cn } from "@/lib/utils";

/**
 * Ventana modal sobre el elemento `<dialog>` del navegador: atrapa el foco, se cierra con Esc y
 * bloquea lo de atrás. Se cierra también al pulsar fuera del contenido. El contenido solo se
 * dibuja mientras está abierta, así que cada apertura empieza con su estado limpio.
 */
export function Dialog({
  open,
  onClose,
  label,
  className,
  children,
}: {
  open: boolean;
  onClose: () => void;
  /** Nombre accesible de la ventana. */
  label: string;
  className?: string;
  children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) {
      dialog.showModal();
      dialog.querySelector<HTMLElement>("[data-autofocus]")?.focus();
    }
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      aria-label={label}
      onClose={onClose}
      onClick={(event) => {
        if (event.target === ref.current) onClose();
      }}
      className={cn("p-0 backdrop:bg-brand-dark/50", className)}
    >
      {open ? children : null}
    </dialog>
  );
}
