import { Info } from "lucide-react";
import { INDICATIVE_NOTICE } from "@/lib/status";
import { cn } from "@/lib/utils";

/** Aviso beige que acompaña a todas las vistas con datos de sensores de bajo costo. */
export function IndicativeNotice({ plainOnMobile }: { plainOnMobile?: boolean }) {
  return (
    <p
      className={cn(
        "flex items-start gap-3 rounded-xl bg-cream px-4 py-3 text-base leading-6 text-ink",
        plainOnMobile && "max-md:rounded-none max-md:bg-transparent max-md:p-0",
      )}
    >
      <Info size={22} className="mt-px shrink-0" aria-hidden="true" />
      {INDICATIVE_NOTICE}
    </p>
  );
}

export function StaleNotice({ show }: { show: boolean }) {
  if (!show) return null;
  return (
    <p role="status" className="rounded-xl bg-cream px-4 py-3 text-sm leading-5 text-ink">
      No pudimos actualizar los datos; lo que ves puede estar desactualizado.
    </p>
  );
}
