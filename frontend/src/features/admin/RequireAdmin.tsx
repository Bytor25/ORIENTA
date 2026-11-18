"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { LoadingState } from "@/components/ui/states";
import { useAuth } from "@/features/admin/AuthProvider";

/** Las vistas de administración solo se muestran con sesión; el servidor la exige de todos modos. */
export function RequireAdmin({ children }: { children: React.ReactNode }) {
  const { admin, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !admin) router.replace("/login");
  }, [loading, admin, router]);

  if (loading || !admin) return <LoadingState label="Verificando sesión…" />;
  return <>{children}</>;
}
