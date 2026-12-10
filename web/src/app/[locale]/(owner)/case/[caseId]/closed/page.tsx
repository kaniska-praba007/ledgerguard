import { setRequestLocale } from "next-intl/server";
import { ClosedScreen } from "@/components/story/ClosedScreen";

export default async function ClosedPage({ params }: { params: Promise<{ locale: string; caseId: string }> }) {
  const { locale, caseId } = await params;
  setRequestLocale(locale);
  return <ClosedScreen caseId={decodeURIComponent(caseId)} />;
}
