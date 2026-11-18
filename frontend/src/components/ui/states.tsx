import { AlertCircle, Inbox } from "lucide-react";

export function LoadingState({ label = "Cargando datos…" }: { label?: string }) {
  return (
    <div className="flex min-h-64 items-center justify-center text-sm text-slate-500">
      <span className="mr-3 h-5 w-5 animate-spin rounded-full border-2 border-leaf border-t-transparent" />
      {label}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex min-h-56 flex-col items-center justify-center rounded-2xl border border-red-100 bg-red-50 p-8 text-center">
      <AlertCircle className="mb-3 text-red-500" />
      <p className="font-semibold text-red-800">No pudimos cargar los datos</p>
      <p className="mt-1 text-sm text-red-600">{message}</p>
    </div>
  );
}

export function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex min-h-56 flex-col items-center justify-center text-center text-slate-500">
      <Inbox className="mb-3" />
      <p>{message}</p>
    </div>
  );
}
