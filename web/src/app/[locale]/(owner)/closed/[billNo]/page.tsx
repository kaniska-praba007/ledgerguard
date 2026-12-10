import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { ClosedScreen } from "@/components/story/ClosedScreen";

const CLOSED_BILLS = new Set(["0457"]);

export default async function ClosedPage({
  params,
}: {
  params: Promise<{ locale: string; billNo: string }>;
}) {
  const { locale, billNo } = await params;
  setRequestLocale(locale);
  if (!CLOSED_BILLS.has(billNo)) notFound();
  return <ClosedScreen />;
}
