import Image from "next/image";
import Link from "next/link";
import { ArrowLeft, CircleAlert, CircleCheck } from "lucide-react";

/** Pantalla de acceso (iniciar sesión, recuperar, contraseña nueva, activar): logo, tarjeta y regreso al mapa. */
export function AccessCard({
  title,
  intro,
  children,
}: {
  title: string;
  intro?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="mx-auto flex w-full max-w-[440px] flex-col items-center gap-6">
      <Link href="/" aria-label="ORIENTA, ir al mapa">
        <Image
          src="/brand/orienta-logo-vertical.svg"
          alt="ORIENTA: Obtención de Resultados de Investigación en Entornos Naturales del Territorio Antioqueño"
          width={162}
          height={116}
          priority
        />
      </Link>
      <div className="w-full md:rounded-xl md:border md:border-line md:bg-surface md:p-6">
        <h1 className="text-2xl font-bold leading-[30px] text-brand">{title}</h1>
        {intro && <div className="mt-2 text-base leading-6 text-ink-soft">{intro}</div>}
        <div className="mt-5">{children}</div>
      </div>
      <Link
        href="/"
        className="inline-flex min-h-11 items-center gap-2 text-sm leading-5 text-brand-dark underline"
      >
        <ArrowLeft size={16} aria-hidden="true" />
        Volver al mapa
      </Link>
    </div>
  );
}

/** Mensaje dentro de la tarjeta: confirmación, aviso o error, siempre con ícono y texto. */
export function AccessMessage({
  tone,
  children,
}: {
  tone: "ok" | "error";
  children: React.ReactNode;
}) {
  const Icon = tone === "ok" ? CircleCheck : CircleAlert;
  return (
    <p
      role={tone === "error" ? "alert" : "status"}
      className={
        tone === "ok"
          ? "flex items-start gap-3 rounded-xl bg-tint px-4 py-3 text-base leading-6 text-ink"
          : "flex items-start gap-3 rounded-xl border-2 border-status-crit bg-surface px-4 py-3 text-base leading-6 text-[#b91c1c]"
      }
    >
      <Icon size={22} className="mt-px shrink-0" aria-hidden="true" />
      <span>{children}</span>
    </p>
  );
}
