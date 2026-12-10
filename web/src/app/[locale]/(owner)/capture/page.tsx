import { setRequestLocale } from "next-intl/server";
import { CaptureScreen } from "@/components/story/CaptureScreen";

export default async function CapturePage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <CaptureScreen />;
}
