"use client";

import Link from "next/link";
import { useState } from "react";
import { ArrowRight, ChevronDown, Clock, MapPin } from "lucide-react";
import { SensorBadge, StationBadge, StationLevel } from "@/components/status/StationBadge";
import { buttonStyles } from "@/components/ui/button";
import { cn, formatDateTime } from "@/lib/utils";
import type { PublicStation } from "@/types/public";

/** Datos de la estación bajo el nombre: dirección, nivel, último dato y sensores. */
export function StationFacts({ station }: { station: PublicStation }) {
  return (
    <>
      <ul className="space-y-2 text-sm leading-5 text-ink-soft">
        <li className="flex items-center gap-2">
          <MapPin size={18} aria-hidden="true" className="shrink-0 text-ink-soft" />
          {station.address ?? "Sin dirección registrada"}
        </li>
        <li>
          <StationLevel station={station} />
        </li>
        <li className="flex items-center gap-2">
          <Clock size={18} aria-hidden="true" className="shrink-0 text-ink-soft" />
          Último dato: {formatDateTime(station.last_message_at)}
        </li>
      </ul>
      <h3 className="mt-4 text-base font-bold leading-6 text-ink">Sensores</h3>
      <ul className="mt-1">
        {station.sensors.map((sensor) => (
          <li
            key={sensor.key}
            className="flex items-center justify-between gap-3 border-t border-line py-2 text-base leading-6 text-ink"
          >
            {sensor.name}
            <SensorBadge state={sensor.state} />
          </li>
        ))}
      </ul>
    </>
  );
}

/**
 * Resumen de estación (C-02). En escritorio es una tarjeta; en celular es una fila que se
 * despliega con el nombre, la dirección y el estado a la vista.
 */
export function StationCard({ station }: { station: PublicStation }) {
  const [open, setOpen] = useState(false);
  const bodyId = `estacion-${station.code}`;

  return (
    <div
      className={cn(
        "border-line bg-surface md:flex md:flex-col md:rounded-xl md:border md:p-5",
        "max-md:border-b max-md:bg-transparent",
      )}
    >
      <button
        type="button"
        aria-expanded={open}
        aria-controls={bodyId}
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-start justify-between gap-3 py-3 text-left md:hidden focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark"
      >
        <span className="min-w-0 space-y-1">
          <span className="block text-lg font-bold leading-6 text-ink">{station.name}</span>
          <span className="block text-sm leading-5 text-ink-soft">
            {station.address ?? "Sin dirección registrada"}
          </span>
          <StationBadge state={station.state} />
        </span>
        <ChevronDown
          size={22}
          aria-hidden="true"
          className={cn("mt-1 shrink-0 transition-transform", open && "rotate-180")}
        />
      </button>

      <div className="hidden md:block">
        <h2 className="text-lg font-bold leading-6 text-ink">{station.name}</h2>
        <p className="mt-1 text-sm leading-5 text-ink-soft">ID {station.code}</p>
        <div className="mt-3 mb-3">
          <StationBadge state={station.state} />
        </div>
      </div>

      <div
        id={bodyId}
        className={cn("flex-1 pb-4 md:flex md:flex-col md:pb-0", !open && "max-md:hidden")}
      >
        <p className="mb-3 text-sm leading-5 text-ink-soft md:hidden">ID {station.code}</p>
        <div className="flex-1">
          <StationFacts station={station} />
        </div>
        <Link
          href={`/stations/${encodeURIComponent(station.code)}`}
          aria-label={`Ver estación ${station.name}`}
          className={buttonStyles("primary", "mt-5 w-full")}
        >
          Ver estación
          <ArrowRight size={20} aria-hidden="true" />
        </Link>
      </div>
    </div>
  );
}
