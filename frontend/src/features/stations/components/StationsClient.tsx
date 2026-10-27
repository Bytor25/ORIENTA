"use client";

import { useEffect, useState } from "react";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { stationsApi } from "@/api/services/stations";
import type { Station } from "@/types";
import { StationCard } from "@/features/stations/components/StationCard";

export function StationsClient() {
  const [stations, setStations] = useState<Station[]>();
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    stationsApi
      .list(controller.signal)
      .then(setStations)
      .catch((e: Error) => {
        if (e.name !== "AbortError") setError(e.message);
      });
    return () => controller.abort();
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!stations) return <LoadingState />;
  if (!stations.length)
    return <EmptyState message="Aun no hay estaciones configuradas" />;

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {stations.map((station) => (
        <StationCard key={station.id} station={station} />
      ))}
    </div>
  );
}