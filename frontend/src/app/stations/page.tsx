import { StationsClient } from "@/features/stations/components/StationsClient";

export default function StationsPage() {
  return (
    <div className="space-y-7">
      <header>
        <p className="text-sm font-semibold text-leaf">RED IOT</p>
        <h1 className="mt-1 text-3xl font-bold tracking-tight">Estaciones</h1>
        <p className="mt-2 text-slate-500">Explora cada punto de monitoreo de la red ambiental.</p>
      </header>
      <StationsClient />
    </div>
  );
}
