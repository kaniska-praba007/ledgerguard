import { SupplierPageClient } from "@/components/story/SupplierPageClient";

export default async function SupplierPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  return <SupplierPageClient token={token} />;
}
