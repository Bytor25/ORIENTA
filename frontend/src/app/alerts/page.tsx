import { AlertsClient } from "@/features/alerts/components/AlertsClient";

export default function AlertsPage() {
  return <div className="space-y-7"><header><p className="text-sm font-semibold text-leaf">CENTRO DE EVENTOS</p><h1 className="mt-1 text-3xl font-bold tracking-tight">Alertas</h1><p className="mt-2 text-slate-500">Eventos que requieren atención, agrupados por severidad.</p></header><AlertsClient /></div>;
}
