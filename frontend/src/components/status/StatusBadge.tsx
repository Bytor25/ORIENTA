import { Check, Pause, TriangleAlert } from "lucide-react";
import type { LucideIcon } from "lucide-react";
import { StatusPill, type StatusTone } from "@/components/ui/status-pill";
import { statusLabels } from "@/i18n/es";
import type { StationStatus } from "@/types";

const tones: Record<StationStatus, { tone: StatusTone; icon: LucideIcon }> = {
  online: { tone: "ok", icon: Check },
  warning: { tone: "warn", icon: TriangleAlert },
  offline: { tone: "inactive", icon: Pause },
};

export function StatusBadge({ status }: { status: StationStatus }) {
  const { tone, icon } = tones[status];
  return <StatusPill tone={tone} icon={icon} label={statusLabels.station[status]} />;
}
