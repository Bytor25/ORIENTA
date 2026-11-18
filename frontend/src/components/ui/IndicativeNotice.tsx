import { Info } from "lucide-react";
import { INDICATIVE_NOTICE } from "@/lib/status";

export function IndicativeNotice() {
  return (
    <p className="flex items-start gap-2 rounded-xl border border-sky-100 bg-sky-50 px-4 py-3 text-xs text-sky-800">
      <Info size={15} className="mt-0.5 shrink-0" />
      {INDICATIVE_NOTICE}
    </p>
  );
}

export function StaleNotice({ show }: { show: boolean }) {
  if (!show) return null;
  return (
    <p
      role="status"
      className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-800"
    >
      No pudimos actualizar los datos; lo que ves puede estar desactualizado.
    </p>
  );
}
