import { setRequestLocale } from "next-intl/server";
import { SendScreen } from "@/components/story/SendScreen";

export default async function SendPage({
  params,
  searchParams,
}: {
  params: Promise<{ locale: string; caseId: string }>;
  searchParams: Promise<{ round?: string; edit?: string }>;
}) {
  const { locale, caseId } = await params;
  const { round, edit } = await searchParams;
  setRequestLocale(locale);
  return <SendScreen caseId={decodeURIComponent(caseId)} round={round === "2" ? 2 : 1} startEditing={edit === "1"} />;
}
