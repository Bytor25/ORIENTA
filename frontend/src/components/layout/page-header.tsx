import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { IndicativeNotice } from "@/components/ui/IndicativeNotice";

/**
 * Encabezado de las vistas con datos de sensores: título con subrayado amarillo y el aviso beige
 * de datos indicativos. En celular el título va en una franja verde de lado a lado.
 */
export function PageHeader({
  title,
  back,
  badge,
  meta,
}: {
  title: string;
  /** Enlace «← Estaciones» sobre el título. */
  back?: { href: string; label: string };
  /** Etiqueta de estado junto al título. */
  badge?: React.ReactNode;
  /** Línea de datos bajo el título (ID, dirección, nivel, último dato). */
  meta?: React.ReactNode;
}) {
  return (
    <header>
      {/* Celular */}
      <div className="-mx-4 -mt-6 mb-4 md:hidden sm:-mx-6">
        <h1 className="bg-brand px-4 py-3 text-2xl font-bold leading-[30px] text-white sm:px-6">
          {title}
        </h1>
      </div>
      {back && (
        <Link
          href={back.href}
          className="mb-3 inline-flex min-h-8 items-center gap-2 text-sm leading-5 text-brand-dark underline"
        >
          <ArrowLeft size={16} aria-hidden="true" />
          {back.label}
        </Link>
      )}
      <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between md:gap-6">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <h1 className="hidden text-[32px] font-bold leading-10 text-brand md:block">{title}</h1>
            {badge}
          </div>
          <div className="mt-1 hidden h-1 w-12 bg-accent md:block" aria-hidden="true" />
          {meta && <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2">{meta}</div>}
        </div>
        <div className="md:max-w-[512px] md:shrink-0">
          <IndicativeNotice plainOnMobile />
        </div>
      </div>
    </header>
  );
}
