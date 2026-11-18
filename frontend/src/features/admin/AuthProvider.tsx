"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { adminGet, adminSend, type Admin } from "@/api/admin";

interface AuthState {
  admin: Admin | null;
  /** true mientras se averigua si hay una sesión abierta. */
  loading: boolean;
  unseen: number;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  /** Actualiza los datos mostrados (por ejemplo, tras editar el nombre). */
  setAdmin: (admin: Admin) => void;
  refreshUnseen: () => void;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [admin, setAdmin] = useState<Admin | null>(null);
  const [loading, setLoading] = useState(true);
  const [unseen, setUnseen] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    adminGet<Admin>("/auth/me", controller.signal)
      .then(setAdmin)
      .catch(() => setAdmin(null))
      .finally(() => setLoading(false));
    return () => controller.abort();
  }, []);

  const refreshUnseen = useCallback(() => {
    adminGet<{ count: number }>("/admin/alerts/unseen-count")
      .then((r) => setUnseen(r.count))
      .catch(() => undefined);
  }, []);

  // Contador de alertas sin ver de la barra lateral: se refresca cada minuto.
  useEffect(() => {
    if (!admin) {
      setUnseen(0);
      return;
    }
    refreshUnseen();
    const timer = setInterval(refreshUnseen, 60_000);
    return () => clearInterval(timer);
  }, [admin, refreshUnseen]);

  const login = useCallback(async (email: string, password: string) => {
    setAdmin(await adminSend<Admin>("POST", "/auth/login", { email, password }));
  }, []);

  const logout = useCallback(async () => {
    try {
      await adminSend("POST", "/auth/logout");
    } finally {
      setAdmin(null);
      router.push("/");
    }
  }, [router]);

  return (
    <AuthContext.Provider value={{ admin, loading, unseen, login, logout, setAdmin, refreshUnseen }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth debe usarse dentro de AuthProvider");
  return ctx;
}
