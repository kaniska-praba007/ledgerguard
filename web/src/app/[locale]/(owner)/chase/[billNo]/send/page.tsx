import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { SendScreen } from "@/components/story/SendScreen";

const CHASE_BILLS = new Set(["0457"]);

export default async function SendPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string; billNo: string }>;
  searchParams: Promise<{ round?: string; edit?: string }>;
}) {
  const { locale, billNo } = await params;
  const { round, edit } = await searchParams;
  setRequestLocale(locale);
  if (!CHASE_BILLS.has(billNo)) notFound();
  return <SendScreen round={round === "second" ? "second" : "first"} startEditing={edit === "1"} />;
}
