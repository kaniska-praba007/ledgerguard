import { setRequestLocale } from "next-intl/server";
import { CaPackScreen } from "@/components/story/CaPackScreen";

export default async function PackPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <CaPackScreen />;
}
