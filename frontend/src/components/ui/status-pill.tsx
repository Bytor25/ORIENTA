import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

export type StatusTone =
  "ok" | "info" | "warn" | "crit" | "nodata" | "inactive" | "hidden" | "pending" | "off";

// Las clases se escriben completas para que Tailwind las encuentre.
const toneBg: Record<StatusTone, string> = {
  ok: "bg-status-ok",
  info: "bg-status-info",
  warn: "bg-status-warn",
  crit: "bg-status-crit",
  nodata: "bg-status-nodata",
  inactive: "bg-status-inactive",
  hidden: "bg-status-hidden text-ink",
  pending: "bg-status-pending",
  off: "bg-status-off",
};

/** Círculo de color con ícono: el estado nunca depende solo del color (RNF-02). */
function Dot({
  tone,
  icon: Icon,
  size,
}: {
  tone: StatusTone;
  icon: LucideIcon;
  size: "md" | "sm";
}) {
  const box = size === "md" ? "size-5 rounded-xl" : "size-[18px] rounded-[9px]";
  return (
    <span
      aria-hidden="true"
      className={cn("grid shrink-0 place-items-center text-white", box, toneBg[tone])}
    >
      <Icon size={size === "md" ? 12 : 11} strokeWidth={2.5} />
    </span>
  );
}

/** Etiqueta de estado con borde: estación, archivo de descarga, alerta, cuenta. */
export function StatusPill({
  tone,
  icon,
  label,
  className,
}: {
  tone: StatusTone;
  icon: LucideIcon;
  label: string;
  className?: string;
}) {
  return (
    <span
      className={cn(
        "inline-flex min-h-8 items-center gap-2 whitespace-nowrap rounded-xl border border-line bg-surface py-[5px] pl-1.5 pr-3 text-sm font-bold leading-5 text-ink",
        className,
      )}
    >
      <Dot tone={tone} icon={icon} size="md" />
      {label}
    </span>
  );
}

/** Estado de un sensor dentro de una lista: círculo pequeño y texto, sin borde. */
export function StatusInline({
  tone,
  icon,
  label,
  large,
}: {
  tone: StatusTone;
  icon: LucideIcon;
  label: string;
  /** Con el círculo de 20 px (línea de nivel de la estación) en vez del pequeño de las listas. */
  large?: boolean;
}) {
  return (
    <span className="inline-flex items-center gap-2 text-sm leading-5 text-ink">
      <Dot tone={tone} icon={icon} size={large ? "md" : "sm"} />
      {label}
    </span>
  );
}
