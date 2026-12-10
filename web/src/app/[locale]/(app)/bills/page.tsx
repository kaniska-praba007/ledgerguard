import { setRequestLocale } from "next-intl/server";
import { BillListClient } from "@/components/BillListClient";

export default async function BillsPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);

  return <BillListClient />;
}
