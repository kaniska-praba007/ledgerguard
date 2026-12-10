import { setRequestLocale } from "next-intl/server";
import { WhyContent } from "@/components/story/WhyContent";

/** O5 as a page of its own, for links from anywhere (the same content as the sheet). */
export default async function WhyPage({ params }: { params: Promise<{ locale: string; caseId: string }> }) {
  const { locale, caseId } = await params;
  setRequestLocale(locale);
  return (
    <div className="mx-auto max-w-2xl px-5 pt-4">
      <WhyContent caseId={decodeURIComponent(caseId)} />
    </div>
  );
}
