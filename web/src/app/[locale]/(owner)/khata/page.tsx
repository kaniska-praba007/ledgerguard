import { setRequestLocale } from "next-intl/server";
import { KhataScreen } from "@/components/story/KhataScreen";

export default async function KhataPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <KhataScreen />;
}
