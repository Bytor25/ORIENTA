"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  adminGet,
  adminSend,
  AdminApiError,
  type AdminStation,
  type CreatedStation,
  type Credentials,
  type Place,
} from "@/api/admin";
import { publicApi } from "@/api/services/public";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { Button, Field, inputClass, PageHeader } from "@/features/admin/ui";
import { StationSensorsPanel } from "@/features/admin/StationSensorsPanel";
import type { CatalogSensor } from "@/types/public";

const LocationMap = dynamic(() => import("@/features/map/components/LocationMap"), {
  ssr: false,
  loading: () => <div className="h-64 w-full animate-pulse rounded-2xl bg-slate-100" />,
});

const num = (text: string) => (text.trim() === "" ? null : Number(text.replace(",", ".")));

/** Crear (sin `id`) o editar (con `id`) una estación (V-14 y V-06). */
export function StationFormClient({ id }: { id?: number }) {
  const router = useRouter();
  const editing = id !== undefined;
  const [catalog, setCatalog] = useState<CatalogSensor[]>([]);
  const [original, setOriginal] = useState<AdminStation>();
  const [loadError, setLoadError] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [address, setAddress] = useState("");
  const [lat, setLat] = useState("");
  const [lon, setLon] = useState("");
  const [sensors, setSensors] = useState<string[]>([]);
  const [fields, setFields] = useState<Record<string, string>>({});
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [places, setPlaces] = useState<Place[]>([]);
  const [created, setCreated] = useState<CreatedStation>();

  useEffect(() => {
    publicApi
      .catalog()
      .then(setCatalog)
      .catch(() => undefined);
    if (!editing) return;
    adminGet<AdminStation>(`/admin/stations/${id}`)
      .then((s) => {
        setOriginal(s);
        setName(s.name);
        setDescription(s.description ?? "");
        setAddress(s.address ?? "");
        setLat(s.latitude === null ? "" : String(s.latitude));
        setLon(s.longitude === null ? "" : String(s.longitude));
      })
      .catch((e: Error) => setLoadError(e.message));
  }, [editing, id]);

  async function searchAddress() {
    setPlaces([]);
    try {
      setPlaces(await adminGet<Place[]>(`/admin/geocode?q=${encodeURIComponent(address)}`));
    } catch (e) {
      setError(e instanceof AdminApiError ? e.message : "No se pudo buscar la dirección");
    }
  }

  /** Un clic en el mapa completa las coordenadas y busca la dirección (HU-2.3.2); se puede corregir a mano. */
  async function pickOnMap(latitude: number, longitude: number) {
    setLat(String(latitude));
    setLon(String(longitude));
    setPlaces([]);
    setError("");
    try {
      const place = await adminGet<Place | null>(
        `/admin/geocode/reverse?lat=${latitude}&lon=${longitude}`,
      );
      if (place) setAddress(place.address);
    } catch {
      // Sin dirección automática: queda la que ya estaba y se puede escribir a mano.
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    setFields({});
    try {
      const body = {
        name,
        description: description || null,
        address: address || null,
        latitude: num(lat),
        longitude: num(lon),
      };
      if (editing) {
        await adminSend("PATCH", `/admin/stations/${id}`, { ...body, version: original!.version });
        router.push("/admin/stations");
      } else {
        setCreated(
          await adminSend<CreatedStation>("POST", "/admin/stations", { ...body, sensors }),
        );
      }
    } catch (err) {
      if (err instanceof AdminApiError) {
        setFields(err.fields);
        setError(Object.keys(err.fields).length ? "Revise los campos marcados" : err.message);
      } else setError("No fue posible guardar");
    } finally {
      setBusy(false);
    }
  }

  if (created) return <CredentialsView created={created} />;
  if (loadError) return <ErrorState message={loadError} />;
  if (editing && !original) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="ADMINISTRACIÓN"
        title={editing ? `Editar ${original?.name}` : "Nueva estación"}
      />
      <Card className="max-w-2xl">
        <form onSubmit={submit} className="space-y-4">
          <Field label="Nombre" error={fields.name}>
            <input
              className={inputClass}
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={120}
            />
          </Field>
          <Field label="Descripción (opcional)" error={fields.description}>
            <textarea
              className={inputClass}
              rows={2}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </Field>
          <Field
            label="Dirección"
            error={fields.address}
            hint="Puede buscarla para llenar las coordenadas"
          >
            <div className="flex gap-2">
              <input
                className={inputClass}
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
              <Button
                type="button"
                variant="ghost"
                className="mt-1 shrink-0"
                disabled={address.trim().length < 3}
                onClick={searchAddress}
              >
                Buscar
              </Button>
            </div>
          </Field>
          {places.length > 0 && (
            <ul className="rounded-xl border border-slate-200 text-sm">
              {places.map((p) => (
                <li key={`${p.latitude},${p.longitude}`}>
                  <button
                    type="button"
                    className="w-full px-3 py-2 text-left hover:bg-slate-50"
                    onClick={() => {
                      setAddress(p.address);
                      setLat(String(p.latitude));
                      setLon(String(p.longitude));
                      setPlaces([]);
                    }}
                  >
                    {p.address}
                  </button>
                </li>
              ))}
            </ul>
          )}
          <div>
            <p className="mb-1 text-sm font-medium text-slate-700">Ubicación en el mapa</p>
            <LocationMap
              label="Mapa para elegir la ubicación de la estación"
              latitude={num(lat)}
              longitude={num(lon)}
              onPick={pickOnMap}
            />
            <p className="mt-1 text-xs text-slate-500">
              Haga clic en el mapa para marcar el punto: se completan las coordenadas y la
              dirección.
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Latitud" error={fields.latitude}>
              <input
                className={inputClass}
                inputMode="decimal"
                value={lat}
                onChange={(e) => setLat(e.target.value)}
              />
            </Field>
            <Field label="Longitud" error={fields.longitude}>
              <input
                className={inputClass}
                inputMode="decimal"
                value={lon}
                onChange={(e) => setLon(e.target.value)}
              />
            </Field>
          </div>

          {!editing && (
            <fieldset>
              <legend className="text-sm font-medium text-slate-700">Sensores</legend>
              <div className="mt-2 flex flex-wrap gap-4">
                {catalog.map((s) => (
                  <label key={s.key} className="flex items-center gap-2 text-sm">
                    <input
                      type="checkbox"
                      checked={sensors.includes(s.key)}
                      onChange={(e) =>
                        setSensors(
                          e.target.checked
                            ? [...sensors, s.key]
                            : sensors.filter((k) => k !== s.key),
                        )
                      }
                    />
                    {s.name}
                  </label>
                ))}
              </div>
              {fields.sensors && (
                <p role="alert" className="mt-1 text-xs text-red-600">
                  {fields.sensors}
                </p>
              )}
            </fieldset>
          )}

          {error && (
            <p role="alert" className="text-sm text-red-600">
              {error}
            </p>
          )}
          <div className="flex gap-2">
            <Button type="submit" disabled={busy}>
              {busy ? "Guardando…" : editing ? "Guardar cambios" : "Crear estación"}
            </Button>
            <Link href="/admin/stations">
              <Button type="button" variant="ghost">
                Cancelar
              </Button>
            </Link>
          </div>
        </form>
      </Card>
      {editing && <StationSensorsPanel stationId={id} />}
    </div>
  );
}

/** Credenciales de conexión (C-12): se muestran una sola vez. */
function CredentialsView({ created }: { created: CreatedStation }) {
  const c: Credentials = created.credentials;
  const rows: [string, string][] = [
    ["Usuario", c.username],
    ["Contraseña", c.password],
    ["Tópico de publicación", c.topic],
  ];
  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="ESTACIÓN CREADA"
        title={`${created.station.name} (${created.station.code})`}
      />
      <Card className="max-w-2xl space-y-4">
        <p
          role="alert"
          className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900"
        >
          Copie estas credenciales ahora: <strong>no se volverán a mostrar</strong>. Si las pierde,
          deberá regenerarlas.
        </p>
        {!c.broker_synced && (
          <p className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-600">
            El bróker aún no tiene estas credenciales instaladas (no hay integración con el bróker
            en este entorno): la estación todavía no puede publicar con ellas.
          </p>
        )}
        {rows.map(([label, value]) => (
          <div key={label}>
            <p className="text-xs font-medium text-slate-500">{label}</p>
            <div className="mt-1 flex gap-2">
              <code className="block flex-1 overflow-x-auto rounded-lg bg-slate-100 px-3 py-2 text-sm">
                {value}
              </code>
              <Button
                type="button"
                variant="ghost"
                onClick={() => navigator.clipboard?.writeText(value)}
              >
                Copiar
              </Button>
            </div>
          </div>
        ))}
        <Link href="/admin/stations">
          <Button>Ir a estaciones</Button>
        </Link>
      </Card>
    </div>
  );
}
