import { cn } from "@/lib/utils";
import { sensorStateLabels, stationTone } from "@/lib/status";
import type { AlertLevel, SensorState, StationState } from "@/types/public";

export function StationBadge({ state, level }: { state: StationState; level: AlertLevel }) {
  const tone = stationTone(state, level);
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ring-inset",
        tone.badge,
      )}
    >
      <span className={cn("h-1.5 w-1.5 rounded-full", tone.dot)} />
      {tone.label}
    </span>
  );
}

const sensorTone: Record<SensorState, string> = {
  Ok: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  Warning: "bg-amber-50 text-amber-700 ring-amber-600/20",
  Offline: "bg-slate-100 text-slate-600 ring-slate-500/20",
};

export function SensorBadge({ state }: { state: SensorState }) {
  return (
    <span
      className={cn(
        "rounded-full px-2 py-0.5 text-[11px] font-semibold ring-1 ring-inset",
        sensorTone[state],
      )}
    >
      {sensorStateLabels[state]}
    </span>
  );
}
