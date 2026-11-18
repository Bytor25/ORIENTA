import { cn } from "@/lib/utils";
import { statusLabels } from "@/i18n/es";
import type { StationStatus } from "@/types";

const colors: Record<StationStatus, string> = {
  online: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  warning: "bg-amber-50 text-amber-700 ring-amber-600/20",
  offline: "bg-slate-100 text-slate-600 ring-slate-500/20",
};

const dotColors: Record<StationStatus, string> = {
  online: "bg-emerald-500",
  warning: "bg-amber-500",
  offline: "bg-slate-400",
};

export function StatusBadge({ status }: { status: StationStatus }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset",
        colors[status],
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", dotColors[status])} />
      {statusLabels.station[status]}
    </span>
  );
}
