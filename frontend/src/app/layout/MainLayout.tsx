import { AppShell } from "@/components/layout/app-shell";

export function MainLayout({ children }: { children: React.ReactNode }) {
  return <AppShell>{children}</AppShell>;
}