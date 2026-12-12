import { setRequestLocale } from "next-intl/server";
import { NeedsScreen } from "@/components/story/NeedsScreen";

export default async function NeedsPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <NeedsScreen />;
}
