import { setRequestLocale } from "next-intl/server";
import { CaseScreen } from "@/components/story/CaseScreen";

/** Any case, opened by its id alone: from a nudge, a link or the khata page. */
export default async function CasePage({ params }: { params: Promise<{ locale: string; caseId: string }> }) {
  const { locale, caseId } = await params;
  setRequestLocale(locale);
  return <CaseScreen caseId={decodeURIComponent(caseId)} />;
}
