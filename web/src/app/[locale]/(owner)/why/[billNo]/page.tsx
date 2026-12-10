import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { WhyContent } from "@/components/story/WhyContent";

const WHY_BILLS = new Set(["0457"]);

/** O5 as a page of its own, for links from anywhere (the same content as the drawer). */
export default async function WhyPage({
  params,
}: {
  params: Promise<{ locale: string; billNo: string }>;
}) {
  const { locale, billNo } = await params;
  setRequestLocale(locale);
  if (!WHY_BILLS.has(billNo)) notFound();
  return (
    <div className="px-5 pt-4">
      <WhyContent />
    </div>
  );
}
