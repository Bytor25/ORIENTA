"use client";

import { ArrowRight, X } from "lucide-react";
import { StationBadge } from "@/components/status/StationBadge";
import { buttonStyles, IconButton } from "@/components/ui/button";
import { StationFacts } from "@/features/stations/components/StationCard";
import type { PublicStation } from "@/types/public";

/** Contenido de la ventana que se abre al elegir una estación en el mapa. */
export function StationPopup({
  station,
  onOpen,
  onClose,
}: {
  station: PublicStation;
  onOpen: () => void;
  onClose: () => void;
}) {
  return (
    <div className="w-[min(320px,calc(100vw-48px))] p-4 text-left">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <p className="text-lg font-bold leading-6 text-ink">{station.name}</p>
          <p className="text-sm leading-5 text-ink-soft">ID {station.code}</p>
        </div>
        <IconButton aria-label="Cerrar" onClick={onClose} className="-mr-2 -mt-2">
          <X size={22} aria-hidden="true" />
        </IconButton>
      </div>
      <div className="my-3">
        <StationBadge state={station.state} />
      </div>
      <StationFacts station={station} />
      <a
        href={`/stations/${encodeURIComponent(station.code)}`}
        onClick={(event) => {
          event.preventDefault();
          onOpen();
        }}
        className={buttonStyles("primary", "mt-4 w-full")}
      >
        Ver estación
        <ArrowRight size={20} aria-hidden="true" />
      </a>
    </div>
  );
}
