"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { adminGet, type DeletedStation } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { Button, PageHeader } from "@/features/admin/ui";
import { formatDate } from "@/lib/utils";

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
      <PageHeader eyebrow="ADMINISTRACIÓN" title="Estaciones eliminadas">
        <Link href="/admin/stations">
          <Button variant="ghost">Volver a estaciones</Button>
        </Link>
      </PageHeader>
      {items.length === 0 ? (
        <EmptyState message="No hay estaciones eliminadas" />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {items.map((s) => (
            <Card key={s.id}>
              <p className="text-xs font-semibold uppercase tracking-widest text-slate-400">
                {s.code}
              </p>
              <h2 className="mt-1 text-lg font-bold">{s.name}</h2>
              <p className="mt-2 text-sm text-slate-500">
                {s.address ?? "Sin dirección registrada"}
              </p>
              <dl className="mt-4 space-y-1 border-t border-slate-100 pt-4 text-sm">
                <div>
                  <dt className="inline text-slate-400">Eliminada: </dt>
                  <dd className="inline">{formatDate(s.deleted_at)}</dd>
                </div>
                <div>
                  <dt className="inline text-slate-400">Por: </dt>
                  <dd className="inline">
                    {s.deleted_by ? (s.deleted_by.name ?? "Usuario no disponible") : "—"}
                  </dd>
                </div>
                <div>
                  <dt className="inline text-slate-400">Motivo: </dt>
                  <dd className="inline">{s.reason ?? "—"}</dd>
                </div>
              </dl>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
