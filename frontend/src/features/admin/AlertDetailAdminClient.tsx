"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { adminGet, type AlertDetail } from "@/api/admin";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { AlertBadge } from "@/features/admin/AdminAlertsClient";
import { useAuth } from "@/features/admin/AuthProvider";
import { Button, PageHeader } from "@/features/admin/ui";
import { formatDate } from "@/lib/utils";

export function AlertDetailAdminClient({ id }: { id: number }) {
  const { refreshUnseen } = useAuth();
  const [alert, setAlert] = useState<AlertDetail>();
  const [error, setError] = useState("");

  // Abrir el detalle la marca como vista para este administrador: se actualiza el contador.
  useEffect(() => {
    adminGet<AlertDetail>(`/admin/alerts/${id}`)
      .then((a) => {
        setAlert(a);
        refreshUnseen();
      })
      .catch((e: Error) => setError(e.message));
  }, [id, refreshUnseen]);

  if (error) return <ErrorState message={error} />;
  if (!alert) return <LoadingState />;

  const evidence = alert.evidence_table ?? [];
  const columns = evidence.length ? Object.keys(evidence[0]) : [];

  return (
    <div className="space-y-6">
      <PageHeader eyebrow="ALERTA" title={alert.type}>
        <Link href="/admin/alerts">
          <Button variant="ghost">Volver a alertas</Button>
        </Link>
      </PageHeader>
      <Card className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <AlertBadge state={alert.state} />
          <time className="text-sm text-slate-500">{formatDate(alert.opened_at)}</time>
          {alert.closed_at && (
            <span className="text-sm text-slate-400">Cerrada {formatDate(alert.closed_at)}</span>
          )}
        </div>
        <p className="text-slate-700">{alert.description}</p>
        <dl className="grid gap-2 text-sm sm:grid-cols-2">
          {alert.station && (
            <div>
              <dt className="inline text-slate-400">Estación: </dt>
              <dd className="inline">
                {alert.station.name} ({alert.station.code})
              </dd>
            </div>
          )}
          {alert.sensor && (
            <div>
              <dt className="inline text-slate-400">Sensor: </dt>
              <dd className="inline">{alert.sensor}</dd>
            </div>
          )}
          {alert.variable && (
            <div>
              <dt className="inline text-slate-400">Variable: </dt>
              <dd className="inline">{alert.variable}</dd>
            </div>
          )}
          {alert.administrator && (
            <div>
              <dt className="inline text-slate-400">Usuario: </dt>
              <dd className="inline">{alert.administrator.name ?? "Usuario no disponible"}</dd>
            </div>
          )}
        </dl>
        {alert.extra && (
          <pre className="overflow-x-auto rounded-lg bg-slate-50 p-3 text-xs">
            {JSON.stringify(alert.extra, null, 2)}
          </pre>
        )}
      </Card>

      {alert.state !== "Informative" && (
        <Card className="overflow-hidden p-0">
          <div className="border-b border-slate-100 p-5">
            <h2 className="font-bold">Evidencia: últimos registros al generarse</h2>
          </div>
          {evidence.length === 0 ? (
            <p className="p-5 text-sm text-slate-400">Sin registros de evidencia</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-400">
                  <tr>
                    {columns.map((c) => (
                      <th key={c} className="px-5 py-3 font-semibold">
                        {c}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {evidence.map((row, i) => (
                    <tr key={i}>
                      {columns.map((c) => (
                        <td key={c} className="px-5 py-3">
                          {String(row[c] ?? "")}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
