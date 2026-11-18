import Link from "next/link";
import { ArrowUpRight, MapPin } from "lucide-react";
import { Card } from "@/components/ui/card";
import { SensorBadge, StationBadge } from "@/components/status/StationBadge";
import { formatDate } from "@/lib/utils";
import type { PublicStation } from "@/types/public";

/** Resumen de estación (C-02): nombre, ID, estado, dirección y estado de cada sensor. */
export function StationCard({ station }: { station: PublicStation }) {
  return (
    <Card className="group transition hover:-translate-y-1 hover:shadow-xl">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-leaf">
            {station.code}
          </p>
          <h2 className="mt-1 text-lg font-bold">{station.name}</h2>
        </div>
        <StationBadge state={station.state} level={station.alert_level} />
      </div>

      <p className="mt-4 flex items-center gap-2 text-sm text-slate-500">
        <MapPin size={16} className="shrink-0" />
        {station.address ?? "Sin dirección registrada"}
      </p>

      <ul className="mt-4 space-y-1.5">
        {station.sensors.map((sensor) => (
          <li key={sensor.key} className="flex items-center justify-between gap-2 text-sm">
            <span className="text-slate-600">{sensor.name}</span>
            <SensorBadge state={sensor.state} />
          </li>
        ))}
      </ul>

      <div className="mt-5 flex items-end justify-between border-t border-slate-100 pt-4">
        <div>
          <p className="text-[11px] uppercase tracking-wide text-slate-400">Último envío</p>
          <p className="mt-1 text-sm font-medium">{formatDate(station.last_message_at, true)}</p>
        </div>
        <Link
          href={`/stations/${encodeURIComponent(station.code)}`}
          aria-label={`Ver ${station.name}`}
          className="grid h-10 w-10 place-items-center rounded-full bg-ink text-white transition group-hover:bg-leaf"
        >
          <ArrowUpRight size={18} />
        </Link>
      </div>
    </Card>
  );
}
