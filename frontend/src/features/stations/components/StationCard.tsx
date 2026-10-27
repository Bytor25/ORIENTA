import Link from "next/link";
import { ArrowUpRight, MapPin } from "lucide-react";
import { Card } from "@/components/ui/card";
import { StatusBadge } from "@/components/status/StatusBadge";
import { formatDate } from "@/lib/utils";
import type { Station } from "@/types";

export function StationCard({ station }: { station: Station }) {
  return (
    <Card className="group transition hover:-translate-y-1 hover:shadow-xl">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-leaf">
            Estacion
          </p>
          <h2 className="mt-1 text-lg font-bold">{station.name}</h2>
        </div>
        <StatusBadge status={station.status} />
      </div>

      <p className="mt-5 flex items-center gap-2 text-sm text-slate-500">
        <MapPin size={16} />
        {station.location.description}
      </p>

      <div className="mt-6 flex items-end justify-between border-t border-slate-100 pt-4">
        <div>
          <p className="text-[11px] uppercase tracking-wide text-slate-400">
            Ultimo reporte
          </p>
          <p className="mt-1 text-sm font-medium">
            {formatDate(station.last_update, true)}
          </p>
        </div>
        <Link
          href={`/stations/${station.id}`}
          aria-label={`Ver ${station.name}`}
          className="grid h-10 w-10 place-items-center rounded-full bg-ink text-white transition group-hover:bg-leaf"
        >
          <ArrowUpRight size={18} />
        </Link>
      </div>
    </Card>
  );
}