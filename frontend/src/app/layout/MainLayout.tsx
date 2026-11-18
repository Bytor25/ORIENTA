import { AppShell } from "@/components/layout/app-shell";
import { AuthProvider } from "@/features/admin/AuthProvider";

export function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <AuthProvider>
      <AppShell>{children}</AppShell>
    </AuthProvider>
  );
}
