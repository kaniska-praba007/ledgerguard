import { notFound } from "next/navigation";
import { setRequestLocale } from "next-intl/server";
import { PassportScreen } from "@/components/story/PassportScreen";
import { PASSPORT_ID } from "@/lib/mock/story/fixtures";

export default async function PassportPage({
  params,
}: {
  params: Promise<{ locale: string; id: string }>;
}) {
  const { locale, id } = await params;
  setRequestLocale(locale);
  if (id !== PASSPORT_ID) notFound();
  return <PassportScreen />;
}
