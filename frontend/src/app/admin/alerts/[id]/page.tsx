import { AlertDetailAdminClient } from "@/features/admin/AlertDetailAdminClient";

export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <AlertDetailAdminClient id={Number(id)} />;
}
