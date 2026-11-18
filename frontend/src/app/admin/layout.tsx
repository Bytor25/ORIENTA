import { RequireAdmin } from "@/features/admin/RequireAdmin";

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return <RequireAdmin>{children}</RequireAdmin>;
}
