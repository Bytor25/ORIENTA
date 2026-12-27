"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bell,
  Braces,
  ChartLine,
  ChevronDown,
  CircleUserRound,
  Cpu,
  Download,
  LogIn,
  LogOut,
  Map,
  RadioTower,
  Settings,
  Users,
  Wrench,
  type LucideIcon,
} from "lucide-react";
import { useAuth } from "@/features/admin/AuthProvider";
import { cn } from "@/lib/utils";

/** `sidebar`: columna fija de escritorio. `drawer`: menú lateral del celular. */
type Variant = "sidebar" | "drawer";

const itemBase =
  "flex min-h-11 w-full items-center gap-3 rounded-xl px-3 py-2 text-left text-base leading-[22px] " +
  "focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark";

function itemClass(active: boolean, variant: Variant) {
  if (active) {
    return cn(
      itemBase,
      "font-bold",
      variant === "sidebar" ? "bg-brand-dark text-white" : "bg-tint text-brand-dark",
    );
  }
  return cn(itemBase, "text-ink hover:bg-tint");
}

function iconClass(active: boolean, variant: Variant) {
  return active && variant === "sidebar" ? "text-accent" : "text-brand-dark";
}

function NavItem({
  href,
  label,
  icon: Icon,
  active,
  variant,
  badge,
  onNavigate,
}: {
  href: string;
  label: string;
  icon?: LucideIcon;
  active: boolean;
  variant: Variant;
  badge?: React.ReactNode;
  onNavigate?: () => void;
}) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      onClick={onNavigate}
      className={cn(itemClass(active, variant), !Icon && "pl-11")}
    >
      {Icon && (
        <Icon size={20} aria-hidden="true" className={cn("shrink-0", iconClass(active, variant))} />
      )}
      <span className="min-w-0 flex-1">{label}</span>
      {badge}
    </Link>
  );
}

function Group({
  heading,
  variant,
  divider,
  children,
}: {
  heading: string;
  variant: Variant;
  /** En el celular los grupos se separan con una línea y no con título. */
  divider?: boolean;
  children: React.ReactNode;
}) {
  return (
    <div className={cn(variant === "drawer" && divider && "mt-2 border-t border-line pt-2")}>
      <h2
        className={cn(
          variant === "sidebar"
            ? "px-3 pb-1 pt-3 text-xs font-bold leading-4 text-ink-soft"
            : "sr-only",
        )}
      >
        {heading}
      </h2>
      <div className="space-y-0">{children}</div>
    </div>
  );
}

export function MainNav({ variant, onNavigate }: { variant: Variant; onNavigate?: () => void }) {
  const pathname = usePathname();
  const { admin, unseen, logout } = useAuth();
  const [accountOpen, setAccountOpen] = useState(false);
  const [analyticsOpen, setAnalyticsOpen] = useState(pathname.startsWith("/admin/calibration"));

  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));
  const item = (href: string, label: string, icon?: LucideIcon, badge?: React.ReactNode) => (
    <NavItem
      href={href}
      label={label}
      icon={icon}
      active={isActive(href)}
      variant={variant}
      badge={badge}
      onNavigate={onNavigate}
    />
  );

  if (!admin) {
    return (
      <nav aria-label="Principal" className="w-full">
        {item("/", "Mapa", Map)}
        {item("/stations", "Estaciones", RadioTower)}
        {item("/downloads", "Generar archivos de descarga", Download)}
        <div className="mt-3 border-t border-line pt-3">
          <Link
            href="/login"
            onClick={onNavigate}
            className={cn(itemBase, "items-start py-2.5 hover:bg-tint")}
          >
            <LogIn size={20} aria-hidden="true" className="mt-px shrink-0 text-brand-dark" />
            <span>
              <span className="block text-base leading-[22px] text-ink">Iniciar sesión</span>
              <span className="block text-sm leading-5 text-ink-soft">
                Solo para administradores
              </span>
            </span>
          </Link>
        </div>
      </nav>
    );
  }

  const unseenBadge =
    unseen > 0 ? (
      <span
        aria-label={`${unseen} alertas sin ver`}
        className="grid h-[22px] min-w-[22px] place-items-center rounded-[11px] bg-status-crit px-1.5 text-xs font-bold text-white"
      >
        {unseen}
      </span>
    ) : undefined;

  return (
    <nav aria-label="Principal" className="w-full">
      <div className="mb-2">
        <button
          type="button"
          aria-expanded={accountOpen}
          aria-controls={`cuenta-${variant}`}
          onClick={() => setAccountOpen((value) => !value)}
          title={admin.email}
          className="flex min-h-14 w-full items-center gap-3 rounded-xl border border-line bg-surface px-3 py-2 text-left hover:bg-tint focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark"
        >
          <CircleUserRound size={24} aria-hidden="true" className="shrink-0 text-brand-dark" />
          <span className="min-w-0 flex-1">
            <span className="block truncate text-sm font-bold leading-5 text-ink">
              {admin.name}
            </span>
            <span className="block text-sm leading-5 text-ink-soft">Administrador</span>
          </span>
          <ChevronDown
            size={18}
            aria-hidden="true"
            className={cn("shrink-0 transition-transform", accountOpen && "rotate-180")}
          />
        </button>
        {accountOpen && (
          <div id={`cuenta-${variant}`} className="mt-1">
            {item("/admin/profile", "Mi perfil", CircleUserRound)}
            <button type="button" onClick={logout} className={itemClass(false, variant)}>
              <LogOut size={20} aria-hidden="true" className="shrink-0 text-brand-dark" />
              Cerrar sesión
            </button>
          </div>
        )}
      </div>

      <Group heading="Consulta" variant={variant}>
        {item("/", "Mapa", Map)}
        {item("/stations", "Estaciones", RadioTower)}
        {item("/downloads", "Descargas", Download)}
      </Group>

      <Group heading="Seguimiento" variant={variant} divider>
        {item("/admin/alerts", "Alertas", Bell, unseenBadge)}
        <button
          type="button"
          aria-expanded={analyticsOpen}
          aria-controls={`analitica-${variant}`}
          onClick={() => setAnalyticsOpen((value) => !value)}
          className={itemClass(false, variant)}
        >
          <ChartLine size={20} aria-hidden="true" className="shrink-0 text-brand-dark" />
          <span className="min-w-0 flex-1">Analítica de datos</span>
          <ChevronDown
            size={18}
            aria-hidden="true"
            className={cn("shrink-0 transition-transform", analyticsOpen && "rotate-180")}
          />
        </button>
        {analyticsOpen && (
          <div id={`analitica-${variant}`}>
            {item("/admin/calibration", "Calibración")}
            {/* Aún no existe la función: se muestra como en el diseño, sin enlace. */}
            <div aria-disabled="true" className={cn(itemBase, "gap-2 pl-11 text-ink-soft")}>
              <span>Estimación</span>
              <span className="rounded-xl bg-cream px-[7px] py-0.5 text-xs leading-4 text-ink">
                Por confirmar
              </span>
            </div>
          </div>
        )}
      </Group>

      <Group heading="Administración" variant={variant} divider>
        {item("/admin/stations", "Administrar estaciones", Wrench)}
        {item("/admin/sensors", "Catálogo de sensores", Cpu)}
        {item("/admin/formats", "Formatos MQTT", Braces)}
        {item("/admin/config", "Configuración", Settings)}
        {item("/admin/administrators", "Administradores", Users)}
      </Group>
    </nav>
  );
}
