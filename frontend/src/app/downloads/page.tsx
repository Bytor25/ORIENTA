import { DownloadsClient } from "@/features/downloads/DownloadsClient";

type Params = Promise<Record<string, string | string[] | undefined>>;

const list = (v: string | string[] | undefined) => (Array.isArray(v) ? v : v ? [v] : []);

// Los filtros de la tabla desde la que se llegó (HU-3.3.1) llegan precargados.
export default async function Page({ searchParams }: { searchParams: Params }) {
  const q = await searchParams;
  return (
    <DownloadsClient
      preload={{ stations: list(q.station), sensors: list(q.sensor), variables: list(q.variable) }}
    />
  );
}
