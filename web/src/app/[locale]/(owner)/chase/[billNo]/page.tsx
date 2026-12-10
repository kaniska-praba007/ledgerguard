import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { ChaseScreen } from "@/components/story/ChaseScreen";

// The mock story has one chase case; the API will serve any bill with an open case.
const CHASE_BILLS = new Set(["0457"]);

export default async function ChasePage({
  params,
}: {
  params: Promise<{ locale: string; billNo: string }>;
}) {
  const { locale, billNo } = await params;
  setRequestLocale(locale);
  if (!CHASE_BILLS.has(billNo)) notFound();
  return <ChaseScreen />;
}
