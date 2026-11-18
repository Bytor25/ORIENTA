import { ResetPasswordClient } from "@/features/admin/RecoveryClient";

export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ token?: string }>;
}) {
  const { token } = await searchParams;
  return <ResetPasswordClient token={token ?? ""} />;
}
