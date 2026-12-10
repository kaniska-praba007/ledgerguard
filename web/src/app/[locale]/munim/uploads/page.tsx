import { setRequestLocale } from "next-intl/server";
import { UploadsScreen } from "@/components/story/UploadsScreen";

export default async function UploadsPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <UploadsScreen />;
}
