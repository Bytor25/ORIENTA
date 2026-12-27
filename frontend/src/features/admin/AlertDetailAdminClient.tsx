"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { adminGet, type AlertDetail } from "@/api/admin";
import { ArrowLeft } from "lucide-react";
import { buttonStyles } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { AlertBadge } from "@/features/admin/AdminAlertsClient";
import { useAuth } from "@/features/admin/AuthProvider";
import { PageHeader, tableClass, tdClass, thClass } from "@/features/admin/ui";
import { formatDateTime } from "@/lib/utils";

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
      <PageHeader title={alert.type}>
        <Link href="/admin/alerts" className={buttonStyles("secondary")}>
          <ArrowLeft size={20} aria-hidden="true" />
          Volver a alertas
        </Link>
      </PageHeader>
      <Card className="space-y-4 p-4 md:p-6">
        <div className="flex flex-wrap items-center gap-3">
          <AlertBadge state={alert.state} />
          <time className="text-base text-ink">{formatDateTime(alert.opened_at)}</time>
          {alert.closed_at && (
            <span className="text-base text-ink-soft">
              Cerrada {formatDateTime(alert.closed_at)}
            </span>
          )}
        </div>
        <p className="text-base leading-6 text-ink">{alert.description}</p>
        <dl className="grid gap-x-6 gap-y-3 text-base sm:grid-cols-2">
          {(
            [
              ["Estación", alert.station && `${alert.station.name} (${alert.station.code})`],
              ["Sensor", alert.sensor],
              ["Variable", alert.variable],
              [
                "Usuario",
                alert.administrator && (alert.administrator.name ?? "Usuario no disponible"),
              ],
            ] as [string, string | null | undefined][]
          )
            .filter(([, value]) => value)
            .map(([term, value]) => (
              <div key={term}>
                <dt className="text-sm leading-5 text-ink-soft">{term}</dt>
                <dd className="font-bold text-ink">{value}</dd>
              </div>
            ))}
        </dl>
        {alert.extra && (
          <pre className="overflow-x-auto rounded-xl bg-canvas p-3 text-sm">
            {JSON.stringify(alert.extra, null, 2)}
          </pre>
        )}
      </Card>

      {alert.state !== "Informative" && (
        <Card className="p-4 md:p-6">
          <h2 className="text-xl font-bold leading-7 text-ink">
            Evidencia: últimos registros al generarse
          </h2>
          {evidence.length === 0 ? (
            <p className="mt-3 text-base text-ink-soft">Sin registros de evidencia</p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className={tableClass}>
                <thead>
                  <tr>
                    {columns.map((c) => (
                      <th key={c} scope="col" className={thClass}>
                        {c}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {evidence.map((row, i) => (
                    <tr key={i}>
                      {columns.map((c) => (
                        <td key={c} className={tdClass}>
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
