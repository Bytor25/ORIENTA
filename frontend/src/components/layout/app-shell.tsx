"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { 
  Bell, 
  LayoutDashboard, 
  Leaf, 
  RadioTower, 
  Search, 
  Settings, 
  HelpCircle, 
  User, 
  LogOut, 
  ChevronDown,
  Moon,
  Sun
} from "lucide-react";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Resumen", icon: LayoutDashboard },
  { href: "/stations", label: "Estaciones", icon: RadioTower },
  { href: "/alerts", label: "Alertas", icon: Bell },
];

// Simulación de notificaciones
const notifications = [
  { id: 1, title: "Alerta de calidad del aire", message: "PM2.5 elevado en Estación Norte", time: "Hace 5 min", unread: true },
  { id: 2, title: "Mantenimiento programado", message: "Estación Sur - mañana 10:00 AM", time: "Hace 1 hora", unread: true },
  { id: 3, title: "Nuevo reporte disponible", message: "Informe semanal generado", time: "Hace 3 horas", unread: false },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [showNotifications, setShowNotifications] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [darkMode, setDarkMode] = useState(false);
  
  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname.startsWith(href);

  const unreadCount = notifications.filter(n => n.unread).length;

  return (
    <div className="min-h-screen">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 flex-col bg-ink px-5 py-7 text-white md:flex lg:w-72">
        <Link href="/" className="flex items-center gap-3 px-2">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-lime text-ink"><Leaf size={21} /></span>
          <span><strong className="block text-lg tracking-tight">Monitoreo UCO</strong><small className="text-emerald-100/60">Información ambiental</small></span>
        </Link>
        <nav className="mt-12 space-y-2">
          {links.map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} className={cn("flex items-center gap-3 rounded-xl px-4 py-3 text-sm font-medium transition", isActive(href) ? "bg-white/10 text-lime" : "text-emerald-50/65 hover:bg-white/5 hover:text-white")}>
              <Icon size={19} />{label}
            </Link>
          ))}
        </nav>
        <div className="mt-auto rounded-2xl border border-white/10 bg-white/5 p-4 text-xs text-emerald-50/60">
          <span className="mb-2 block h-2 w-2 rounded-full bg-lime shadow-[0_0_12px_#b9e768]" />
          Sistema operativo<br />Proveedor: Mock
        </div>
      </aside>

      {/* Header superior para desktop */}
      <header className="sticky top-0 z-20 hidden h-16 items-center justify-between border-b border-emerald-950/5 bg-white/80 px-6 backdrop-blur-md md:ml-64 md:flex lg:ml-72">
        {/* Barra de búsqueda */}
        <div className="relative flex items-center">
          <Search size={18} className="absolute left-3 text-gray-400" />
          <input 
            type="text" 
            placeholder="Buscar estaciones, alertas..." 
            className="h-10 w-72 rounded-xl border border-gray-200 bg-gray-50/50 pl-10 pr-4 text-sm outline-none transition focus:border-emerald-400 focus:bg-white focus:ring-2 focus:ring-emerald-100 lg:w-80"
          />
        </div>

        {/* Acciones del header */}
        <div className="flex items-center gap-2">
          {/* Botón de modo oscuro/claro */}
          <button 
            onClick={() => setDarkMode(!darkMode)}
            className="grid h-10 w-10 place-items-center rounded-xl text-gray-500 transition hover:bg-gray-100 hover:text-gray-700"
            title={darkMode ? "Modo claro" : "Modo oscuro"}
          >
            {darkMode ? <Sun size={20} /> : <Moon size={20} />}
          </button>

          {/* Ayuda */}
          <button 
            className="grid h-10 w-10 place-items-center rounded-xl text-gray-500 transition hover:bg-gray-100 hover:text-gray-700"
            title="Ayuda y soporte"
          >
            <HelpCircle size={20} />
          </button>

          {/* Configuración */}
          <button 
            className="grid h-10 w-10 place-items-center rounded-xl text-gray-500 transition hover:bg-gray-100 hover:text-gray-700"
            title="Configuración"
          >
            <Settings size={20} />
          </button>

          {/* Notificaciones */}
          <div className="relative">
            <button 
              onClick={() => { setShowNotifications(!showNotifications); setShowUserMenu(false); }}
              className="relative grid h-10 w-10 place-items-center rounded-xl text-gray-500 transition hover:bg-gray-100 hover:text-gray-700"
              title="Notificaciones"
            >
              <Bell size={20} />
              {unreadCount > 0 && (
                <span className="absolute right-1.5 top-1.5 flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {/* Dropdown de notificaciones */}
            {showNotifications && (
              <div className="absolute right-0 top-12 w-80 rounded-2xl border border-gray-100 bg-white p-2 shadow-xl">
                <div className="mb-2 flex items-center justify-between px-3 py-2">
                  <h3 className="font-semibold text-gray-800">Notificaciones</h3>
                  <button className="text-xs text-emerald-600 hover:text-emerald-700">Marcar como leídas</button>
                </div>
                <div className="max-h-72 overflow-y-auto">
                  {notifications.map((notification) => (
                    <div 
                      key={notification.id} 
                      className={cn(
                        "cursor-pointer rounded-xl p-3 transition hover:bg-gray-50",
                        notification.unread && "bg-emerald-50/50"
                      )}
                    >
                      <div className="flex items-start gap-3">
                        <div className={cn(
                          "mt-1 h-2 w-2 flex-shrink-0 rounded-full",
                          notification.unread ? "bg-emerald-500" : "bg-gray-300"
                        )} />
                        <div className="flex-1">
                          <p className="text-sm font-medium text-gray-800">{notification.title}</p>
                          <p className="text-xs text-gray-500">{notification.message}</p>
                          <p className="mt-1 text-[11px] text-gray-400">{notification.time}</p>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="mt-2 border-t border-gray-100 pt-2">
                  <Link 
                    href="/alerts" 
                    className="block rounded-xl px-3 py-2 text-center text-sm font-medium text-emerald-600 transition hover:bg-emerald-50"
                    onClick={() => setShowNotifications(false)}
                  >
                    Ver todas las alertas
                  </Link>
                </div>
              </div>
            )}
          </div>

          {/* Separador */}
          <div className="mx-2 h-8 w-px bg-gray-200" />

          {/* Perfil de usuario */}
          <div className="relative">
            <button 
              onClick={() => { setShowUserMenu(!showUserMenu); setShowNotifications(false); }}
              className="flex items-center gap-3 rounded-xl px-3 py-2 transition hover:bg-gray-100"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-emerald-400 to-teal-500 text-sm font-bold text-white">
                JD
              </div>
              <div className="hidden text-left lg:block">
                <p className="text-sm font-semibold text-gray-800">Juan David</p>
                <p className="text-xs text-gray-500">Administrador</p>
              </div>
              <ChevronDown size={16} className="text-gray-400" />
            </button>

            {/* Dropdown de usuario */}
            {showUserMenu && (
              <div className="absolute right-0 top-14 w-56 rounded-2xl border border-gray-100 bg-white p-2 shadow-xl">
                <div className="border-b border-gray-100 px-3 py-3">
                  <p className="font-semibold text-gray-800">Juan David Pérez</p>
                  <p className="text-xs text-gray-500">juan.perez@uco.edu.co</p>
                </div>
                <div className="py-2">
                  <button className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-gray-700 transition hover:bg-gray-50">
                    <User size={18} className="text-gray-400" />
                    Mi perfil
                  </button>
                  <button className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-gray-700 transition hover:bg-gray-50">
                    <Settings size={18} className="text-gray-400" />
                    Configuración
                  </button>
                  <button className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-gray-700 transition hover:bg-gray-50">
                    <HelpCircle size={18} className="text-gray-400" />
                    Ayuda
                  </button>
                </div>
                <div className="border-t border-gray-100 pt-2">
                  <button className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-red-600 transition hover:bg-red-50">
                    <LogOut size={18} />
                    Cerrar sesión
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Header móvil (existente) */}
      <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-emerald-950/5 bg-mist/90 px-5 backdrop-blur md:hidden">
        <Link href="/" className="flex items-center gap-2 font-bold"><Leaf className="text-leaf" />Monitoreo UCO</Link>
        <div className="flex items-center gap-2">
          <button className="relative grid h-9 w-9 place-items-center rounded-full bg-white/80 text-gray-600">
            <Bell size={18} />
            {unreadCount > 0 && (
              <span className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[9px] font-bold text-white">
                {unreadCount}
              </span>
            )}
          </button>
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-emerald-400 to-teal-500 text-xs font-bold text-white">
            JD
          </div>
        </div>
      </header>

      <main className="px-4 pb-28 pt-7 sm:px-7 md:ml-64 md:pb-10 md:pt-9 lg:ml-72 lg:px-10">{children}</main>
      <nav className="fixed inset-x-3 bottom-3 z-30 flex justify-around rounded-2xl border border-emerald-950/5 bg-ink p-2 shadow-2xl md:hidden">
        {links.map(({ href, label, icon: Icon }) => (
          <Link key={href} href={href} className={cn("flex min-w-20 flex-col items-center gap-1 rounded-xl px-3 py-2 text-[11px]", isActive(href) ? "bg-white/10 text-lime" : "text-white/55")}>
            <Icon size={19} />{label}
          </Link>
        ))}
      </nav>
    </div>
  );
}
