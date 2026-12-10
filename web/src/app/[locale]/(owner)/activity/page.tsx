import { setRequestLocale } from "next-intl/server";
import { ActivityScreen } from "@/components/story/ActivityScreen";

export default async function ActivityPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <ActivityScreen />;
}
