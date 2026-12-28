"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { adminGet, type DeletedStation } from "@/api/admin";
import { ArrowLeft } from "lucide-react";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { PageHeader, tableClass, tdClass, thClass } from "@/features/admin/ui";
import { formatDateTime } from "@/lib/utils";

export function DeletedStationsClient() {
  const [items, setItems] = useState<DeletedStation[]>();
  const [error, setError] = useState("");

  useEffect(() => {
    adminGet<DeletedStation[]>("/admin/stations/deleted")
      .then(setItems)
      .catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!items) return <LoadingState />;

  return (
    <div className="space-y-6">
      <PageHeader title="Estaciones eliminadas">
        <Link href="/admin/stations" className={buttonStyles("secondary")}>
          <ArrowLeft size={20} aria-hidden="true" />
          Volver a estaciones
        </Link>
      </PageHeader>
      {items.length === 0 ? (
        <EmptyState
          title="No hay estaciones eliminadas"
          message="Las estaciones que elimines aparecerán aquí."
        />
      ) : (
        <Card className="p-4 md:p-6">
          <table className={`${tableClass} max-md:hidden`}>
            <thead>
              <tr>
                {["Estación", "Dirección", "Eliminada", "Por", "Motivo"].map((h) => (
                  <th key={h} scope="col" className={thClass}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {items.map((s) => (
                <tr key={s.id}>
                  <td className={tdClass}>
                    <span className="font-bold">{s.name}</span>
                    <span className="block text-sm leading-5 text-ink-soft">ID {s.code}</span>
                  </td>
                  <td className={tdClass}>{s.address ?? "Sin dirección registrada"}</td>
                  <td className={tdClass}>{formatDateTime(s.deleted_at)}</td>
                  <td className={tdClass}>
                    {s.deleted_by ? (s.deleted_by.name ?? "Usuario no disponible") : "—"}
                  </td>
                  <td className={tdClass}>{s.reason ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <ul className="divide-y divide-line md:hidden">
            {items.map((s) => (
              <li key={s.id} className="space-y-1 py-3 text-base">
                <p className="text-lg font-bold leading-6 text-ink">{s.name}</p>
                <p className="text-sm text-ink-soft">
                  ID {s.code} · {s.address ?? "Sin dirección registrada"}
                </p>
                <p>Eliminada: {formatDateTime(s.deleted_at)}</p>
                <p>Por: {s.deleted_by ? (s.deleted_by.name ?? "Usuario no disponible") : "—"}</p>
                <p>Motivo: {s.reason ?? "—"}</p>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
