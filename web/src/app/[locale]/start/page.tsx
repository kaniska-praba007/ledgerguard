import { setRequestLocale } from "next-intl/server";
import { StartScreen } from "@/components/session/StartScreen";

export default async function StartPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <StartScreen />;
}
