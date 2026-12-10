import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { UnknownScreen } from "@/components/story/UnknownScreen";

const UNKNOWN_RECORDS = new Set(["ims-tiles"]);

export default async function UnknownPage({
  params,
}: {
  params: Promise<{ locale: string; id: string }>;
}) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  if (!UNKNOWN_RECORDS.has(id)) notFound();
  return <UnknownScreen />;
}
