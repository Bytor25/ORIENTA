import { ActivateAccountClient } from "@/features/admin/ActivateAccountClient";

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;
  return <ActivateAccountClient token={token ?? ""} />;
}
