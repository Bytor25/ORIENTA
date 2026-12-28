"use client";

import { useEffect, useState } from "react";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Bell, Menu, X } from "lucide-react";
import { MainNav } from "@/components/layout/main-nav";
import { SiteFooter } from "@/components/layout/site-footer";
import { IconButton } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { useAuth } from "@/features/admin/AuthProvider";

function Logotype({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <Link href="/" aria-label="ORIENTA, inicio" className="block" onClick={onNavigate}>
      <Image src="/brand/orienta-logotipo.svg" alt="ORIENTA" width={155} height={30} priority />
    </Link>
  );
}

// Pantallas de acceso: sin menú, solo el contenido y el pie de página.
const ACCESS_ROUTES = ["/login", "/recover", "/reset", "/activate"];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { admin, unseen } = useAuth();
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);

  // Si el menú del celular está abierto y la pantalla pasa a escritorio, se cierra: su ventana
  // modal dejaría el resto de la página bloqueado.
  useEffect(() => {
    const desktop = window.matchMedia("(min-width: 768px)");
    const onChange = (event: MediaQueryListEvent) => {
      if (event.matches) setMenuOpen(false);
    };
    desktop.addEventListener("change", onChange);
    return () => desktop.removeEventListener("change", onChange);
  }, []);

  if (ACCESS_ROUTES.includes(pathname)) {
    return (
      <div className="flex min-h-dvh flex-col bg-canvas">
        <main id="contenido" className="flex-1 px-5 py-10 md:py-12">
          {children}
        </main>
        <SiteFooter />
      </div>
    );
  }

  return (
    <div className="min-h-dvh bg-canvas">
      <a
        href="#contenido"
        className="sr-only focus:not-sr-only focus:fixed focus:left-3 focus:top-3 focus:z-50 focus:rounded-xl focus:bg-brand-dark focus:px-4 focus:py-2 focus:text-white"
      >
        Saltar al contenido
      </a>

      {/* Escritorio: barra lateral */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[272px] flex-col gap-4 overflow-y-auto border-r border-line bg-surface px-4 pb-4 pt-6 md:flex">
        <Link href="/" aria-label="ORIENTA, inicio" className="block px-1">
          <Image
            src="/brand/orienta-logo-horizontal.svg"
            alt="ORIENTA: Obtención de Resultados de Investigación en Entornos Naturales del Territorio Antioqueño"
            width={216}
            height={74}
            priority
          />
        </Link>
        <MainNav variant="sidebar" />
      </aside>

      {/* Celular: encabezado y menú lateral */}
      <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-line bg-surface px-1.5 md:hidden">
        <IconButton
          aria-label="Abrir menú"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen(true)}
        >
          <Menu size={24} aria-hidden="true" />
        </IconButton>
        <Logotype />
        {admin ? (
          <Link
            href="/admin/alerts"
            aria-label={unseen > 0 ? `Alertas, ${unseen} sin ver` : "Alertas"}
            className="relative inline-flex size-11 items-center justify-center rounded-xl hover:bg-tint focus-visible:outline focus-visible:outline-[3px] focus-visible:outline-offset-2 focus-visible:outline-brand-dark"
          >
            <Bell size={22} aria-hidden="true" />
            {unseen > 0 && (
              <span
                aria-hidden="true"
                className="absolute right-0.5 top-1 grid h-[18px] min-w-[18px] place-items-center rounded-[9px] bg-status-crit px-1 text-xs font-bold leading-none text-white"
              >
                {unseen}
              </span>
            )}
          </Link>
        ) : (
          <span className="size-11" aria-hidden="true" />
        )}
      </header>
      <Dialog
        open={menuOpen}
        onClose={() => setMenuOpen(false)}
        label="Menú"
        className="m-0 h-dvh max-h-none w-[326px] max-w-[calc(100vw-48px)] bg-transparent md:hidden"
      >
        <div className="flex h-dvh flex-col overflow-y-auto bg-surface px-3 pb-4 pt-1.5">
          <div className="flex items-center justify-between pl-2">
            <Logotype onNavigate={() => setMenuOpen(false)} />
            <IconButton aria-label="Cerrar menú" onClick={() => setMenuOpen(false)} data-autofocus>
              <X size={24} aria-hidden="true" />
            </IconButton>
          </div>
          <div className="pt-3">
            <MainNav variant="drawer" onNavigate={() => setMenuOpen(false)} />
          </div>
        </div>
      </Dialog>

      <div className="flex min-h-dvh flex-col md:pl-[272px]">
        <main id="contenido" className="flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
        <SiteFooter />
      </div>
    </div>
  );
}
