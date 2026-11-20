"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Bell,
  Cpu,
  Download,
  FileJson,
  Leaf,
  LogIn,
  LogOut,
  Map,
  RadioTower,
  Settings2,
  SlidersHorizontal,
  FlaskConical,
  UserRound,
  Users,
} from "lucide-react";
import { useAuth } from "@/features/admin/AuthProvider";
import { cn } from "@/lib/utils";

// Vistas públicas. Las de administración solo aparecen con una sesión abierta; las demás
// (catálogo, formatos, configuración…) aún no tienen interfaz.
const links = [
  { href: "/", label: "Mapa", icon: Map },
  { href: "/stations", label: "Estaciones", icon: RadioTower },
  { href: "/downloads", label: "Descargas", icon: Download },
];

// Correo de contacto del pie de página (C-10, PA-43): pendiente de definir por el equipo.
const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL;

const adminLinks = [
  { href: "/admin/stations", label: "Gestión de estaciones", icon: Settings2 },
  { href: "/admin/alerts", label: "Alertas", icon: Bell },
  { href: "/admin/sensors", label: "Catálogo de sensores", icon: Cpu },
  { href: "/admin/formats", label: "Formatos MQTT", icon: FileJson },
  { href: "/admin/administrators", label: "Administradores", icon: Users },
  { href: "/admin/calibration", label: "Calibración", icon: FlaskConical },
  { href: "/admin/config", label: "Configuración", icon: SlidersHorizontal },
  { href: "/admin/profile", label: "Mi perfil", icon: UserRound },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { admin, unseen, logout } = useAuth();
  const isActive = (href: string) => (href === "/" ? pathname === "/" : pathname.startsWith(href));

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col bg-ink px-5 py-7 text-white md:flex lg:w-72">
        <Link href="/" className="flex items-center gap-3 px-2">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-lime text-ink">
            <Leaf size={21} />
          </span>
          <span>
            <strong className="block text-lg tracking-tight">Monitoreo UCO</strong>
            <small className="text-emerald-100/60">Calidad del aire · Rionegro</small>
          </span>
        </Link>
        <nav className="mt-12 space-y-2" aria-label="Principal">
          {links.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition",
                isActive(href)
                  ? "bg-white/10 text-lime"
                  : "text-emerald-50/65 hover:bg-white/5 hover:text-white",
              )}
            >
              <Icon size={19} />
              {label}
            </Link>
          ))}
        </nav>
        {admin ? (
          <>
            <nav className="mt-8 space-y-2" aria-label="Administración">
              <p className="px-4 text-[11px] font-semibold uppercase tracking-widest text-emerald-100/40">
                Administración
              </p>
              {adminLinks.map(({ href, label, icon: Icon }) => (
                <Link
                  key={href}
                  href={href}
                  className={cn(
                    "flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition",
                    pathname.startsWith(href)
                      ? "bg-white/10 text-lime"
                      : "text-emerald-50/65 hover:bg-white/5 hover:text-white",
                  )}
                >
                  <Icon size={19} />
                  {label}
                  {href === "/admin/alerts" && unseen > 0 && (
                    <span
                      aria-label={`${unseen} alertas sin ver`}
                      className="ml-auto rounded-full bg-red-500 px-2 py-0.5 text-[11px] font-bold text-white"
                    >
                      {unseen}
                    </span>
                  )}
                </Link>
              ))}
            </nav>
            <div className="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4 text-xs text-emerald-50/70">
              <p className="font-semibold text-white">{admin.name}</p>
              <p className="truncate">{admin.email}</p>
              <button
                onClick={logout}
                className="mt-3 flex items-center gap-2 text-lime hover:underline"
              >
                <LogOut size={14} />
                Cerrar sesión
              </button>
            </div>
          </>
        ) : (
          <Link
            href="/login"
            className="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4 text-xs text-emerald-50/70 hover:bg-white/10"
          >
            <span className="flex items-center gap-2 font-semibold text-white">
              <LogIn size={15} />
              Iniciar sesión
            </span>
            Solo para administradores
          </Link>
        )}
      </aside>

      <header className="sticky top-0 z-20 flex h-16 items-center border-b border-emerald-950/5 bg-mist/90 px-5 backdrop-blur md:hidden">
        <Link href="/" className="flex items-center gap-2 font-bold">
          <Leaf className="text-leaf" />
          Monitoreo UCO
        </Link>
        {admin ? (
          <button
            onClick={logout}
            className="ml-auto flex items-center gap-1 text-xs font-semibold text-slate-600"
          >
            <LogOut size={14} />
            Salir
          </button>
        ) : (
          <Link
            href="/login"
            className="ml-auto flex items-center gap-1 text-xs font-semibold text-slate-600"
          >
            <LogIn size={14} />
            Administradores
          </Link>
        )}
      </header>

      <main className="px-4 pb-28 pt-7 sm:px-7 md:ml-64 md:pb-6 md:pt-9 lg:ml-72 lg:px-10">
        {children}
      </main>

      <footer className="px-4 pb-28 text-xs text-slate-500 sm:px-7 md:ml-64 md:pb-8 lg:ml-72 lg:px-10">
        <p>
          © {new Date().getFullYear()} Universidad Católica de Oriente. Datos indicativos de
          sensores de bajo costo.
        </p>
        <p className="mt-1">
          Contacto:{" "}
          {CONTACT_EMAIL ? (
            <a className="underline" href={`mailto:${CONTACT_EMAIL}`}>
              {CONTACT_EMAIL}
            </a>
          ) : (
            "por definir"
          )}
        </p>
      </footer>

      <nav
        aria-label="Principal (celular)"
        className="fixed inset-x-3 bottom-3 z-30 flex justify-around overflow-x-auto rounded-2xl border border-emerald-950/5 bg-ink p-2 shadow-2xl md:hidden"
      >
        {[
          ...links,
          ...(admin
            ? adminLinks.map((l) => ({
                ...l,
                label: l.label.replace("Gestión de estaciones", "Gestión"),
              }))
            : []),
        ].map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className={cn(
              "flex min-w-20 flex-col items-center gap-1 rounded-xl px-3 py-2 text-[11px]",
              isActive(href) ? "bg-white/10 text-lime" : "text-white/55",
            )}
          >
            <Icon size={19} />
            {label}
          </Link>
        ))}
      </nav>
    </div>
  );
}
